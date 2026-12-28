import threading

from apscheduler.schedulers.background import BackgroundScheduler

from app.core.config import get_settings

_scheduler: BackgroundScheduler | None = None
_job_lock = threading.Lock()


def _collect_job() -> None:
    from app.db.session import SessionLocal
    from app.services.collector import get_collector
    from app.services.pipeline import run_pipeline

    with _job_lock:
        for platform in get_settings().enabled_platforms:
            try:
                collector = get_collector(platform)
            except ValueError:
                continue
            with SessionLocal() as db:
                run_pipeline(db, collector)


def _supply_job() -> None:
    from app.db.session import SessionLocal
    from app.services.supply.store import refresh_top_supply

    settings = get_settings()
    with _job_lock:
        with SessionLocal() as db:
            refresh_top_supply(
                db,
                limit=settings.supply_refresh_limit,
                pages=settings.supply_refresh_pages,
            )


def start_scheduler() -> None:
    global _scheduler
    settings = get_settings()
    if not settings.scheduler_enabled:
        return
    if _scheduler is not None:
        return

    jobs = []
    if settings.collect_interval_minutes > 0:
        jobs.append(("collect", _collect_job, settings.collect_interval_minutes))
    if settings.supply_refresh_enabled and settings.supply_refresh_interval_minutes > 0:
        jobs.append(
            ("supply", _supply_job, settings.supply_refresh_interval_minutes)
        )
    if not jobs:
        return

    _scheduler = BackgroundScheduler()
    for job_id, func, minutes in jobs:
        _scheduler.add_job(
            func,
            "interval",
            minutes=minutes,
            id=job_id,
            max_instances=1,
            coalesce=True,
        )
    _scheduler.start()
