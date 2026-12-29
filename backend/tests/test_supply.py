from datetime import datetime, timedelta, timezone

from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models import Event, SupplyWork
from app.services.supply.bilibili import (
    clean_title,
    extract_videos,
    probe_event,
    summarize_supply,
)


def test_clean_title_removes_highlight_tags_and_unescapes() -> None:
    assert clean_title('<em class="keyword">美食</em>探店 &amp; 测评') == "美食探店 & 测评"


def test_extract_videos_parses_search_payload() -> None:
    payload = {
        "data": {
            "result": [
                {"result_type": "user", "data": [{"uname": "ignored"}]},
                {
                    "result_type": "video",
                    "data": [
                        {
                            "bvid": "BV1TEST",
                            "title": "<em>美食</em>探店",
                            "author": "测试作者",
                            "mid": 42,
                            "play": "1000",
                            "like": 12,
                            "pubdate": 1700000000,
                        }
                    ],
                },
            ]
        }
    }

    videos = extract_videos(payload)

    assert len(videos) == 1
    video = videos[0]
    assert video["bvid"] == "BV1TEST"
    assert video["title"] == "美食探店"
    assert video["author"] == "测试作者"
    assert video["play"] == 1000
    assert video["pubdate"] == datetime.fromtimestamp(1700000000, tz=timezone.utc).replace(
        tzinfo=None
    )


def test_summarize_supply_counts_recent_works_and_author_concentration() -> None:
    now = datetime(2026, 1, 2, 12, 0, 0)
    videos = [
        {"author": "A", "pubdate": now - timedelta(hours=1)},
        {"author": "A", "pubdate": now - timedelta(hours=2)},
        {"author": "B", "pubdate": now - timedelta(hours=3)},
        {"author": "C", "pubdate": now - timedelta(hours=48)},
    ]

    summary = summarize_supply(videos, now=now)

    assert summary["sampled_videos"] == 4
    assert summary["recent_videos"] == 3
    assert summary["authors"] == 2
    assert summary["head_concentration"] == round((2 / 3) ** 2 + (1 / 3) ** 2, 4)
    assert summary["top_author_share"] == round(2 / 3, 4)
    assert summary["top_authors"][0] == {"author": "A", "works": 2, "share": round(2 / 3, 4)}


def test_summarize_supply_without_recent_works_returns_none_concentration() -> None:
    now = datetime(2026, 1, 2, 12, 0, 0)
    summary = summarize_supply(
        [{"author": "A", "pubdate": now - timedelta(days=3)}], now=now
    )
    assert summary["recent_videos"] == 0
    assert summary["head_concentration"] is None
    assert summary["top_author_share"] is None


def test_probe_event_uses_search_results(monkeypatch) -> None:
    now = datetime(2026, 1, 2, 12, 0, 0)
    videos = [
        {
            "bvid": "BV1",
            "title": "标题",
            "author": "A",
            "play": 100,
            "like": 5,
            "pubdate": now - timedelta(hours=1),
            "url": "https://www.bilibili.com/video/BV1",
        }
    ]
    monkeypatch.setattr(
        "app.services.supply.bilibili.search_videos",
        lambda keyword, pages=1, timeout=10.0: videos,
    )

    result = probe_event("测试话题", pages=1, now=now)

    assert result["keyword"] == "测试话题"
    assert result["source"] == "bilibili_search"
    assert result["summary"]["recent_videos"] == 1
    assert result["top_videos"][0]["title"] == "标题"


def test_supply_work_supports_large_bilibili_ids() -> None:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    now = datetime(2026, 1, 2, 12, 0, 0)
    with SessionLocal() as db:
        event = Event(name="大 mid 事件", first_seen_at=now)
        db.add(event)
        db.flush()
        work = SupplyWork(
            event_id=event.id,
            platform="bilibili",
            bvid="BV1BIGMID",
            title="大 mid 作品",
            author="测试作者",
            mid=3_000_000_000,
            play=3_000_000_000,
            like=3_000_000_000,
        )
        db.add(work)
        db.commit()
        db.refresh(work)
        assert work.mid == 3_000_000_000
        assert work.play == 3_000_000_000
        assert work.like == 3_000_000_000
