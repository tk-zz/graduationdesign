import time
from datetime import datetime, timedelta

from sqlalchemy import select

from app.models import CollectLog, RawItem
from app.services.collector.base import BaseCollector
from app.services.collector.weibo import WeiboHotCollector
from app.services.event.cluster import eventize
from app.services.metric.compute import compute_metrics


def collect(db, collector: BaseCollector | None = None) -> int:
    """采一次数据，10 分钟内同平台同名条目视为重复，返回新增条数。"""
    collector = collector or WeiboHotCollector()
    now = datetime.utcnow()
    existing = {
        (r.platform, r.title)
        for r in db.execute(
            select(RawItem).where(RawItem.fetched_at >= now - timedelta(minutes=10))
        ).scalars().all()
    }
    inserted = 0
    for dto in collector.fetch():
        if (dto.platform, dto.title) in existing:
            continue
        db.add(
            RawItem(
                platform=dto.platform,
                title=dto.title,
                url=dto.url,
                rank=dto.rank,
                heat_value=dto.heat_value,
                keywords=dto.keywords,
                fetched_at=dto.fetched_at or now,
                raw_json=dto.raw_json,
            )
        )
        inserted += 1
    db.commit()
    return inserted


def run_pipeline(db, collector: BaseCollector | None = None) -> dict:
    """跑一次完整管线，并把这次运行记进 collect_log。"""
    collector = collector or WeiboHotCollector()
    platform = collector.platform
    started = time.perf_counter()
    raw_items = new_events = metrics = 0
    status, message = "ok", ""
    try:
        raw_items = collect(db, collector)
        new_events = eventize(db)
        metrics = compute_metrics(db)
    except Exception as exc:  # 不让一次失败中断定时任务，但要把原因记下来
        db.rollback()
        status = "error"
        message = f"{type(exc).__name__}: {exc}"
    duration_ms = int((time.perf_counter() - started) * 1000)

    log = CollectLog(
        platform=platform,
        status=status,
        raw_items=raw_items,
        new_events=new_events,
        metrics=metrics,
        duration_ms=duration_ms,
        message=message or None,
    )
    try:
        db.add(log)
        db.commit()
    except Exception:
        db.rollback()

    return {
        "raw_items": raw_items,
        "new_events": new_events,
        "metrics": metrics,
        "duration_ms": duration_ms,
        "status": status,
        "message": message or None,
    }
