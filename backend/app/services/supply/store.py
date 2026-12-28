"""B 站供给采样的落库与读取。

这里只管理供给侧采样数据，不修改 EventMetric 的 supply_24h / BOI 口径；
现有指标仍使用原始条目数，后续确认口径后再决定是否接入。
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select

from app.models import Event, SupplyWork, utcnow
from app.services.supply.bilibili import search_videos, summarize_supply

_EMPTY_SUMMARY = {
    "window_hours": 24,
    "sampled_videos": 0,
    "recent_videos": 0,
    "authors": 0,
    "head_concentration": None,
    "top_author_share": None,
    "top_authors": [],
}


def _work_payload(work: SupplyWork) -> dict:
    return {
        "id": work.id,
        "bvid": work.bvid,
        "title": work.title,
        "author": work.author,
        "play": work.play,
        "like": work.like,
        "pubdate": work.pubdate.isoformat() if work.pubdate else None,
        "url": work.url,
    }


def latest_supply(
    db,
    event_id: int,
    now: datetime | None = None,
    window_hours: int = 24,
    include_works: bool = False,
    top_n: int = 5,
) -> dict:
    """读取某个事件已保存的供给采样摘要；没有采样时返回空摘要。"""
    now = now or utcnow()
    works = db.execute(
        select(SupplyWork).where(SupplyWork.event_id == event_id)
    ).scalars().all()

    if not works:
        summary = {**_EMPTY_SUMMARY, "window_hours": window_hours}
        result = {
            "source": "bilibili_search",
            "available": False,
            "summary": summary,
            "last_fetched_at": None,
        }
        if include_works:
            result["top_works"] = []
        return result

    videos = [
        {"author": work.author, "pubdate": work.pubdate}
        for work in works
    ]
    summary = summarize_supply(videos, now=now, window_hours=window_hours)
    fetched_values = [work.fetched_at for work in works if work.fetched_at is not None]
    result = {
        "source": "bilibili_search",
        "available": True,
        "summary": summary,
        "last_fetched_at": max(fetched_values).isoformat() if fetched_values else None,
    }
    if include_works:
        top = sorted(
            works,
            key=lambda work: (work.play or 0, work.like or 0),
            reverse=True,
        )[: max(0, top_n)]
        result["top_works"] = [_work_payload(work) for work in top]
    return result


def refresh_event_supply(
    db,
    event: Event,
    pages: int = 2,
    now: datetime | None = None,
    query: str | None = None,
) -> dict:
    """按事件名搜索 B 站作品并写入 SupplyWork，返回累计采样摘要。"""
    now = now or utcnow()
    query = query or event.name
    videos = search_videos(query, pages=pages)

    for video in videos:
        work = db.execute(
            select(SupplyWork).where(
                SupplyWork.event_id == event.id,
                SupplyWork.platform == video["platform"],
                SupplyWork.bvid == video["bvid"],
            )
        ).scalar_one_or_none()
        if work is None:
            work = SupplyWork(
                event_id=event.id,
                platform=video["platform"],
                bvid=video["bvid"],
            )
            db.add(work)
        work.title = video["title"]
        work.author = video["author"]
        work.mid = video["mid"]
        work.play = video["play"]
        work.like = video["like"]
        work.pubdate = video["pubdate"]
        work.url = video["url"]
        work.query = query
        work.fetched_at = now

    db.commit()
    result = latest_supply(db, event.id, now=now, include_works=True)
    result["query"] = query
    result["pages"] = pages
    result["fetched_videos"] = len(videos)
    return result
