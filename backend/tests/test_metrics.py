from datetime import datetime, timedelta

import pytest
from sqlalchemy import select

from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models import Event, EventMetric, RawItem, SupplyWork
from app.services.event.cluster import eventize
from app.services.metric.compute import compute_metrics


def _reset() -> None:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


def _raw(platform: str, title: str, heat: float, at: datetime) -> RawItem:
    return RawItem(
        platform=platform,
        title=title,
        heat_value=heat,
        fetched_at=at,
    )


def _metrics_by_event(db) -> dict[str, EventMetric]:
    rows = db.execute(select(Event, EventMetric).join(EventMetric)).all()
    return {event.name: metric for event, metric in rows}


def test_heat_is_normalized_per_platform() -> None:
    _reset()
    now = datetime(2026, 1, 2, 12, 0, 0)
    with SessionLocal() as db:
        db.add_all(
            [
                _raw("weibo", "苹果", 100, now - timedelta(hours=1)),
                _raw("weibo", "苹果", 50, now - timedelta(hours=25)),
                _raw("weibo", "橘子", 50, now - timedelta(hours=1)),
                _raw("bilibili", "香蕉", 10000, now - timedelta(hours=1)),
            ]
        )
        db.commit()

        assert eventize(db) == 3
        compute_metrics(db, now=now)
        metrics = _metrics_by_event(db)

    assert metrics["苹果"].heat == pytest.approx(100.0)
    assert metrics["橘子"].heat == pytest.approx(50.0)
    assert metrics["香蕉"].heat == pytest.approx(100.0)
    assert metrics["苹果"].heat_growth_24h == pytest.approx(1.0)


def test_boi_does_not_divide_by_zero_when_supply_drops() -> None:
    _reset()
    now = datetime(2026, 1, 2, 12, 0, 0)
    with SessionLocal() as db:
        db.add(_raw("weibo", "只有历史供给", 100, now - timedelta(hours=30)))
        db.commit()
        eventize(db)
        compute_metrics(db, now=now)
        metric = db.execute(select(EventMetric)).scalar_one()

    assert metric.supply_24h == 0
    assert metric.supply_growth == pytest.approx(-1.0)
    assert metric.boi == 0.0


def test_supply_metrics_use_supply_work_when_available() -> None:
    _reset()
    now = datetime(2026, 1, 2, 12, 0, 0)
    with SessionLocal() as db:
        db.add(_raw("weibo", "测试供给", 100, now - timedelta(hours=1)))
        db.commit()

        eventize(db)
        event = db.execute(select(Event)).scalar_one()
        db.add_all(
            [
                SupplyWork(
                    event_id=event.id,
                    bvid="BV1",
                    title="作品1",
                    author="A",
                    pubdate=now - timedelta(hours=1),
                    fetched_at=now,
                ),
                SupplyWork(
                    event_id=event.id,
                    bvid="BV2",
                    title="作品2",
                    author="B",
                    pubdate=now - timedelta(hours=2),
                    fetched_at=now,
                ),
                SupplyWork(
                    event_id=event.id,
                    bvid="BV3",
                    title="作品3",
                    author="A",
                    pubdate=now - timedelta(hours=25),
                    fetched_at=now,
                ),
            ]
        )
        db.commit()

        compute_metrics(db, now=now)
        metric = db.execute(select(EventMetric)).scalar_one()

    assert metric.supply_24h == 2
    assert metric.supply_growth == pytest.approx(1.0)
    assert metric.head_concentration == pytest.approx(0.5)
