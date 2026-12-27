from apscheduler.schedulers.background import BackgroundScheduler

from app.core.config import get_settings

_scheduler: BackgroundScheduler | None = None


def _collect_job() -> None:
    from app.db.session import SessionLocal
    from app.services.collector import get_collector
    from app.services.pipeline import run_pipeline

    for platform in get_settings().enabled_platforms:
        try:
            collector = get_collector(platform)
        except ValueError:
            continue
        with SessionLocal() as db:
            run_pipeline(db, collector)


def start_scheduler() -> None:
    global _scheduler
    settings = get_settings()
    if not settings.scheduler_enabled or settings.collect_interval_minutes <= 0:
        return
    if _scheduler is not None:
        return
    _scheduler = BackgroundScheduler()
    _scheduler.add_job(
        _collect_job,
        "interval",
        minutes=settings.collect_interval_minutes,
        id="collect",
        max_instances=1,
        coalesce=True,
    )
    _scheduler.start()
