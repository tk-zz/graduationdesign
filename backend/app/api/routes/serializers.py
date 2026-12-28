from sqlalchemy import select

from app.models import Event, EventMetric, EventSource, Recommendation
from app.services.supply.store import latest_supply


def metric_to_dict(m: EventMetric | None) -> dict | None:
    if m is None:
        return None
    return {
        "ts": m.ts.isoformat() if m.ts else None,
        "heat": m.heat,
        "heat_growth_24h": m.heat_growth_24h,
        "acceleration": m.acceleration,
        "supply_24h": m.supply_24h,
        "supply_growth": m.supply_growth,
        "head_concentration": m.head_concentration,
        "boi": m.boi,
    }


def event_to_dict(db, ev: Event, metric: EventMetric | None) -> dict:
    platforms = sorted(
        {
            p
            for (p,) in db.execute(
                select(EventSource.platform).where(EventSource.event_id == ev.id)
            ).all()
        }
    )
    return {
        "id": ev.id,
        "name": ev.name,
        "summary": ev.summary,
        "phase": ev.phase,
        "keywords": ev.keywords or [],
        "platforms": platforms,
        "first_seen_at": ev.first_seen_at.isoformat() if ev.first_seen_at else None,
        "last_seen_at": ev.last_seen_at.isoformat() if ev.last_seen_at else None,
        "metric": metric_to_dict(metric),
        "supply": latest_supply(db, ev.id),
    }


def rec_to_dict(db, rec: Recommendation, event: Event, metric: EventMetric | None) -> dict:
    return {
        "id": rec.id,
        "batch_id": rec.batch_id,
        "rank": rec.rank,
        "score": rec.score,
        "sub_scores": rec.sub_scores or {},
        "reason": rec.reason,
        "event": {
            "id": event.id,
            "name": event.name,
            "phase": event.phase,
            "summary": event.summary,
        },
        "metric": metric_to_dict(metric),
        "supply": latest_supply(db, event.id),
    }
