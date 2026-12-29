from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.routes.serializers import event_to_dict, metric_to_dict
from app.core.cache import cache_get, cache_set
from app.db.session import get_db
from app.models import Event, EventMetric, EventSource, RawItem
from app.services.metric.compute import compute_metrics
from app.services.recommend.scoring import latest_metric
from app.services.supply.store import latest_supply, refresh_event_supply

router = APIRouter(prefix="/api/events", tags=["events"])


@router.get("")
def list_events(
    phase: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[dict]:
    cache_key = f"tide:events:list:{phase or 'all'}:{limit}"
    cached = cache_get(cache_key)
    if cached is not None:
        return cached

    stmt = select(Event)
    if phase:
        stmt = stmt.where(Event.phase == phase)
    events = db.execute(stmt).scalars().all()
    rows = []
    for ev in events:
        m = latest_metric(db, ev.id)
        row = event_to_dict(db, ev, m)
        history = db.execute(
            select(EventMetric)
            .where(EventMetric.event_id == ev.id)
            .order_by(EventMetric.ts.desc())
            .limit(48)
        ).scalars().all()
        row["sparkline"] = [
            {"ts": item.ts.isoformat(), "heat": item.heat, "boi": item.boi}
            for item in reversed(history)
        ]
        rows.append(row)
    rows.sort(key=lambda r: (r["metric"] or {}).get("boi") or 0, reverse=True)
    result = rows[:limit]
    cache_set(cache_key, result)
    return result


@router.get("/{event_id}")
def get_event(event_id: int, db: Session = Depends(get_db)) -> dict:
    cache_key = f"tide:events:detail:{event_id}"
    cached = cache_get(cache_key)
    if cached is not None:
        return cached
    ev = db.get(Event, event_id)
    if ev is None:
        raise HTTPException(status_code=404, detail="event not found")
    metrics = db.execute(
        select(EventMetric).where(EventMetric.event_id == ev.id).order_by(EventMetric.ts)
    ).scalars().all()
    sources = db.execute(
        select(RawItem, EventSource)
        .join(EventSource, EventSource.raw_item_id == RawItem.id)
        .where(EventSource.event_id == ev.id)
        .order_by(RawItem.heat_value.desc())
        .limit(20)
    ).all()
    m = metrics[-1] if metrics else None
    data = event_to_dict(db, ev, m)
    data["supply"] = latest_supply(db, ev.id, include_works=True)
    data["metric_history"] = [metric_to_dict(x) for x in metrics]
    data["sources"] = [
        {
            "platform": raw.platform,
            "title": raw.title,
            "url": raw.url,
            "heat": raw.heat_value,
            "fetched_at": raw.fetched_at.isoformat() if raw.fetched_at else None,
        }
        for raw, _ in sources
    ]
    cache_set(cache_key, data)
    return data


@router.get("/{event_id}/supply")
def get_event_supply(event_id: int, db: Session = Depends(get_db)) -> dict:
    cache_key = f"tide:events:supply:{event_id}"
    cached = cache_get(cache_key)
    if cached is not None:
        return cached
    ev = db.get(Event, event_id)
    if ev is None:
        raise HTTPException(status_code=404, detail="event not found")
    data = latest_supply(db, ev.id, include_works=True)
    cache_set(cache_key, data)
    return data


@router.post("/{event_id}/supply/refresh")
def refresh_event_supply_route(
    event_id: int,
    pages: int = Query(2, ge=1, le=5),
    db: Session = Depends(get_db),
) -> dict:
    ev = db.get(Event, event_id)
    if ev is None:
        raise HTTPException(status_code=404, detail="event not found")
    try:
        result = refresh_event_supply(db, ev, pages=pages)
        result["metrics_written"] = compute_metrics(db)
        return result
    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=502,
            detail=f"supply fetch failed: {type(exc).__name__}: {exc}",
        ) from exc
