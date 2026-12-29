"""B 站供给采样的落库与读取。

有可用供给采样时，指标层使用本模块返回的 supply_24h、supply_growth 和
head_concentration；没有采样时回退到原始条目计数。
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta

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
        "evidence_id": f"supply:{work.id}",
        "bvid": work.bvid,
        "title": work.title,
        "author": work.author,
        "play": work.play,
        "like": work.like,
        "pubdate": work.pubdate.isoformat() if work.pubdate else None,
        "url": work.url,
    }


def supply_metric_values(
    db,
    event_id: int,
    now: datetime | None = None,
    window_hours: int = 24,
) -> dict | None:
    """从 SupplyWork 计算指标层需要的供给快照。

    只在已有供给采样时返回结果；没有可用作品时返回 None，让指标层回退到
    原始的 RawItem 计数。作品要求 fetched_at <= now，避免回溯时用到未来数据。
    """
    now = now or utcnow()
    works = db.execute(
        select(SupplyWork).where(
            SupplyWork.event_id == event_id,
            SupplyWork.fetched_at <= now,
        )
    ).scalars().all()
    dated = [work for work in works if work.pubdate is not None]
    if not dated:
        return None

    current_start = now - timedelta(hours=window_hours)
    previous_start = now - timedelta(hours=window_hours * 2)
    recent = [work for work in dated if current_start <= work.pubdate <= now]
    previous = [
        work for work in dated if previous_start <= work.pubdate < current_start
    ]
    if previous:
        supply_growth = (len(recent) - len(previous)) / len(previous)
    else:
        supply_growth = 1.0 if recent else 0.0

    author_counts = Counter(work.author for work in recent if work.author)
    total = sum(author_counts.values())
    hhi = (
        sum((count / total) ** 2 for count in author_counts.values())
        if total
        else None
    )
    return {
        "supply_24h": len(recent),
        "supply_growth": supply_growth,
        "head_concentration": hhi,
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


def refresh_top_supply(
    db,
    limit: int = 5,
    pages: int = 1,
    now: datetime | None = None,
) -> list[dict]:
    """按当前热度取前 N 个事件刷新供给采样，并重算一次指标。"""
    from app.services.metric.compute import compute_metrics
    from app.services.recommend.scoring import latest_metric

    now = now or utcnow()
    events = db.execute(select(Event)).scalars().all()
    rows = [(event, latest_metric(db, event.id, now)) for event in events]
    rows.sort(key=lambda item: (item[1].heat if item[1] else 0), reverse=True)

    results: list[dict] = []
    for event, _metric in rows[: max(0, limit)]:
        try:
            results.append(refresh_event_supply(db, event, pages=pages, now=now))
        except Exception as exc:
            db.rollback()
            results.append(
                {
                    "event_id": event.id,
                    "available": False,
                    "error": f"{type(exc).__name__}: {exc}",
                }
            )
    if results:
        compute_metrics(db, now=now)
    return results
