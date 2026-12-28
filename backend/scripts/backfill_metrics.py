"""按小时回填 EventMetric 历史快照，供趋势图和回溯评估使用。

用法：
    python scripts/backfill_metrics.py --hours 48 --reset

会在每个整点调用一次 compute_metrics，因此回溯时只使用该时刻之前的数据。
注意：事件聚合本身仍是基于当前全部数据完成的，所以这只是第一版回溯口径。
"""

import argparse
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import delete  # noqa: E402

from app.db.base import Base  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
from app.models import EventMetric  # noqa: E402
from app.services.metric.compute import compute_metrics  # noqa: E402


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def main() -> int:
    parser = argparse.ArgumentParser(description="回填事件指标历史快照")
    parser.add_argument("--hours", type=int, default=48, help="回溯多少小时")
    parser.add_argument("--step-hours", type=int, default=1, help="每隔几小时一个快照")
    parser.add_argument("--reset", action="store_true", help="先删除已有 EventMetric")
    args = parser.parse_args()

    Base.metadata.create_all(engine)
    now = _utcnow().replace(minute=0, second=0, microsecond=0)
    start = now - timedelta(hours=max(0, args.hours))
    step = max(1, args.step_hours)

    with SessionLocal() as db:
        if args.reset:
            db.execute(delete(EventMetric))
            db.commit()
            print("cleared event_metric")

        t = start
        total = 0
        while t <= now:
            written = compute_metrics(db, now=t)
            total += written
            print(f"{t.isoformat()} metrics={written}")
            t += timedelta(hours=step)
        print("done, written:", total)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
