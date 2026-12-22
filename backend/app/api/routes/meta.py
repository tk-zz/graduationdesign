from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import CollectLog
from app.services.collector.mock import MockCollector
from app.services.collector.weibo import WeiboHotCollector
from app.services.pipeline import run_pipeline

router = APIRouter(prefix="/api", tags=["meta"])


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.post("/pipeline/run")
def run(
    platform: str = Query("weibo", description="weibo | mock"),
    db: Session = Depends(get_db),
) -> dict:
    collector = MockCollector() if platform == "mock" else WeiboHotCollector()
    return run_pipeline(db, collector)


@router.get("/pipeline/logs")
def pipeline_logs(
    limit: int = Query(20, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.execute(
        select(CollectLog).order_by(CollectLog.id.desc()).limit(limit)
    ).scalars().all()
    return [
        {
            "id": r.id,
            "platform": r.platform,
            "status": r.status,
            "raw_items": r.raw_items,
            "new_events": r.new_events,
            "metrics": r.metrics,
            "duration_ms": r.duration_ms,
            "message": r.message,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


@router.get("/stats")
def stats(db: Session = Depends(get_db)) -> dict:
    from sqlalchemy import func

    from app.models import Event, RawItem

    raw_count = db.execute(select(func.count()).select_from(RawItem)).scalar() or 0
    event_count = db.execute(select(func.count()).select_from(Event)).scalar() or 0
    platforms = [
        {"platform": p, "count": c}
        for p, c in db.execute(
            select(RawItem.platform, func.count()).group_by(RawItem.platform)
        ).all()
    ]
    daily = [
        {"date": d, "count": c}
        for d, c in db.execute(
            select(func.date(RawItem.fetched_at), func.count())
            .group_by(func.date(RawItem.fetched_at))
            .order_by(func.date(RawItem.fetched_at))
        ).all()
    ]
    latest_log = db.execute(
        select(CollectLog).order_by(CollectLog.id.desc()).limit(1)
    ).scalar_one_or_none()
    return {
        "raw_items": raw_count,
        "events": event_count,
        "platforms": platforms,
        "daily_raw": daily,
        "latest_collect_at": latest_log.created_at.isoformat() if latest_log else None,
    }
