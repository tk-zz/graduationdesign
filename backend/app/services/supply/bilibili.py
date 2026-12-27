"""B 站公开搜索结果的供给侧数据探测。

说明：
- 只读取公开视频元数据（标题、作者、播放/点赞、发布时间），不下载视频、不登录。
- 目前用于验证“近 24 小时新增作品数 / 头部集中度”能否从公开搜索结果中得到；
  不写入数据库，也不改变现有 BOI 的计算口径。
- 搜索结果按相关度返回，这里是采样口径，不是平台全量新增作品数。
"""

from __future__ import annotations

import html
import re
from collections import Counter
from datetime import datetime, timedelta, timezone

import httpx

SEARCH_API = "https://api.bilibili.com/x/web-interface/search/all/v2"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
    ),
    "Referer": "https://search.bilibili.com/",
}
_TAG_RE = re.compile(r"<[^>]+>")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def clean_title(text: str) -> str:
    """去掉 B 站搜索高亮标签（<em>）并还原 HTML 实体。"""
    return html.unescape(_TAG_RE.sub("", text or "")).strip()


def _to_int(value) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _to_datetime(value) -> datetime | None:
    ts = _to_int(value)
    if ts <= 0:
        return None
    return datetime.fromtimestamp(ts, tz=timezone.utc).replace(tzinfo=None)


def extract_videos(payload: dict) -> list[dict]:
    """从 search/all/v2 响应中取出视频结果。"""
    groups = (payload.get("data") or {}).get("result") or []
    videos: list[dict] = []
    for group in groups:
        if group.get("result_type") != "video":
            continue
        for item in group.get("data") or []:
            bvid = item.get("bvid")
            title = clean_title(str(item.get("title") or ""))
            if not bvid or not title:
                continue
            videos.append(
                {
                    "platform": "bilibili",
                    "bvid": str(bvid),
                    "title": title,
                    "author": str(item.get("author") or "").strip(),
                    "mid": _to_int(item.get("mid")),
                    "play": _to_int(item.get("play")),
                    "like": _to_int(item.get("like")),
                    "pubdate": _to_datetime(item.get("pubdate")),
                    "url": f"https://www.bilibili.com/video/{bvid}",
                }
            )
    return videos


def search_videos(keyword: str, pages: int = 1, timeout: float = 10.0) -> list[dict]:
    """按关键词搜索 B 站视频，返回公开元数据；网络或接口异常向上抛出。"""
    results: list[dict] = []
    seen: set[str] = set()
    page_count = max(1, pages)
    with httpx.Client(headers=HEADERS, timeout=timeout, follow_redirects=True) as client:
        for page in range(1, page_count + 1):
            resp = client.get(SEARCH_API, params={"keyword": keyword, "page": page})
            resp.raise_for_status()
            payload = resp.json()
            if payload.get("code") != 0:
                raise RuntimeError(
                    f"bilibili search error: {payload.get('message') or payload.get('code')}"
                )
            page_videos = extract_videos(payload)
            if not page_videos:
                break
            for video in page_videos:
                if video["bvid"] in seen:
                    continue
                seen.add(video["bvid"])
                results.append(video)
    return results


def summarize_supply(
    videos: list[dict],
    now: datetime | None = None,
    window_hours: int = 24,
) -> dict:
    """对一组采样作品计算供给侧摘要。

    头部集中度使用作者作品份额的 HHI：sum(share_i^2)，越接近 1 越集中。
    """
    now = now or _utcnow()
    cutoff = now - timedelta(hours=window_hours)
    recent = [
        v for v in videos if v.get("pubdate") and cutoff <= v["pubdate"] <= now
    ]
    author_counts = Counter(v["author"] for v in recent if v.get("author"))
    total = sum(author_counts.values())
    hhi = (
        sum((count / total) ** 2 for count in author_counts.values())
        if total
        else None
    )
    top = author_counts.most_common(5)
    return {
        "window_hours": window_hours,
        "sampled_videos": len(videos),
        "recent_videos": len(recent),
        "authors": len(author_counts),
        "head_concentration": round(hhi, 4) if hhi is not None else None,
        "top_author_share": round(top[0][1] / total, 4) if total else None,
        "top_authors": [
            {"author": author, "works": count, "share": round(count / total, 4)}
            for author, count in top
        ],
    }


def probe_event(
    keyword: str,
    pages: int = 2,
    now: datetime | None = None,
) -> dict:
    """探测一个事件关键词的 B 站供给侧采样结果。"""
    videos = search_videos(keyword, pages=pages)
    summary = summarize_supply(videos, now=now)
    top_videos = sorted(
        videos,
        key=lambda v: (v.get("play") or 0, v.get("like") or 0),
        reverse=True,
    )[:5]
    return {
        "keyword": keyword,
        "source": "bilibili_search",
        "pages": pages,
        "summary": summary,
        "top_videos": [
            {
                "title": v["title"],
                "author": v["author"],
                "play": v["play"],
                "like": v["like"],
                "pubdate": v["pubdate"].isoformat() if v.get("pubdate") else None,
                "url": v["url"],
            }
            for v in top_videos
        ],
    }
