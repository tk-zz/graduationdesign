from datetime import datetime, timedelta

from sqlalchemy import select

from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models import Event, SupplyWork
from app.services.supply.store import latest_supply, refresh_event_supply


def _reset() -> None:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


def _video(bvid: str, author: str, play: int, pubdate: datetime) -> dict:
    return {
        "platform": "bilibili",
        "bvid": bvid,
        "title": f"标题-{bvid}",
        "author": author,
        "mid": 1,
        "play": play,
        "like": 5,
        "pubdate": pubdate,
        "url": f"https://www.bilibili.com/video/{bvid}",
    }


def test_latest_supply_without_works_returns_empty_summary() -> None:
    _reset()
    with SessionLocal() as db:
        event = Event(name="暂无供给的事件", keywords=[])
        db.add(event)
        db.commit()
        db.refresh(event)

        result = latest_supply(db, event.id, include_works=True)

    assert result["available"] is False
    assert result["summary"]["recent_videos"] == 0
    assert result["top_works"] == []


def test_refresh_supply_stores_works_and_deduplicates(monkeypatch) -> None:
    _reset()
    now = datetime(2026, 1, 2, 12, 0, 0)
    first = [
        _video("BV1", "A", 100, now - timedelta(hours=1)),
        _video("BV2", "B", 300, now - timedelta(hours=2)),
    ]
    second = [
        _video("BV1", "A", 150, now - timedelta(hours=1)),
        _video("BV3", "B", 200, now - timedelta(hours=3)),
    ]

    def fake_search(keyword, pages=1, timeout=10.0):
        return first

    monkeypatch.setattr("app.services.supply.store.search_videos", fake_search)

    with SessionLocal() as db:
        event = Event(name="测试供给事件", keywords=[])
        db.add(event)
        db.commit()
        db.refresh(event)

        result = refresh_event_supply(db, event, pages=1, now=now)
        assert result["available"] is True
        assert result["summary"]["sampled_videos"] == 2
        assert result["summary"]["recent_videos"] == 2
        assert result["summary"]["head_concentration"] == 0.5
        assert [w["bvid"] for w in result["top_works"]] == ["BV2", "BV1"]
        assert len(db.execute(select(SupplyWork)).scalars().all()) == 2

        monkeypatch.setattr("app.services.supply.store.search_videos", lambda *a, **k: second)
        result = refresh_event_supply(db, event, pages=1, now=now)
        works = db.execute(select(SupplyWork)).scalars().all()

        assert len(works) == 3
        assert {w.bvid for w in works} == {"BV1", "BV2", "BV3"}
        assert result["summary"]["recent_videos"] == 3
        assert result["summary"]["authors"] == 2
        assert result["query"] == "测试供给事件"
        assert result["fetched_videos"] == 2
