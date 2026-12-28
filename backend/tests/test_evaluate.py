from datetime import datetime

from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models import Account, Event, EventMetric
from app.services.evaluate.backtest import evaluate_recommendations


def _reset() -> None:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


def _metric(event_id: int, ts: datetime, heat: float) -> EventMetric:
    return EventMetric(
        event_id=event_id,
        ts=ts,
        heat=heat,
        heat_growth_24h=0.0,
        acceleration=0.0,
        supply_24h=1,
        supply_growth=0.0,
        head_concentration=0.5,
        boi=1.0,
    )


def test_evaluate_recommendations_returns_windows() -> None:
    _reset()
    t0 = datetime(2026, 1, 1, 0, 0, 0)
    t1 = datetime(2026, 1, 1, 1, 0, 0)
    t2 = datetime(2026, 1, 1, 2, 0, 0)

    with SessionLocal() as db:
        account = Account(name="评估账号", domain="测试", formats=["竖屏"])
        db.add(account)
        events = {
            "事件甲": Event(name="事件甲", first_seen_at=t0),
            "事件乙": Event(name="事件乙", first_seen_at=t0),
            "事件丙": Event(name="事件丙", first_seen_at=t0),
        }
        db.add_all(events.values())
        db.commit()
        for event in events.values():
            db.refresh(event)

        db.add_all(
            [
                _metric(events["事件甲"].id, t0, 80),
                _metric(events["事件甲"].id, t1, 90),
                _metric(events["事件甲"].id, t2, 70),
                _metric(events["事件乙"].id, t0, 60),
                _metric(events["事件乙"].id, t1, 50),
                _metric(events["事件乙"].id, t2, 95),
                _metric(events["事件丙"].id, t0, 40),
                _metric(events["事件丙"].id, t1, 80),
                _metric(events["事件丙"].id, t2, 60),
            ]
        )
        db.commit()
        db.refresh(account)

        result = evaluate_recommendations(
            db,
            account,
            horizon_hours=1,
            top_k=1,
            now=datetime(2026, 1, 1, 3, 0, 0),
        )

    assert len(result["windows"]) == 2
    assert result["aggregate"]["window_count"] == 2
    assert result["aggregate"]["recommendation_hit_rate"] is not None
