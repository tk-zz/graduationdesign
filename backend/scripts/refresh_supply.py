"""为当前事件批量刷新 B 站供给采样并写入 supply_work 表。

用法：
    python scripts/refresh_supply.py --limit 5 --pages 2

该脚本会写数据库，但不会修改 EventMetric 的 supply_24h / BOI 口径。
"""

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select  # noqa: E402

from app.db.base import Base  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
from app.models import Event  # noqa: E402
from app.services.metric.compute import compute_metrics  # noqa: E402
from app.services.recommend.scoring import latest_metric  # noqa: E402
from app.services.supply.store import refresh_event_supply  # noqa: E402


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def main() -> int:
    parser = argparse.ArgumentParser(description="刷新事件的 B 站供给采样")
    parser.add_argument("--limit", type=int, default=5, help="最多刷新多少个事件")
    parser.add_argument("--pages", type=int, default=2, help="每个关键词取几页搜索结果")
    parser.add_argument("--delay", type=float, default=1.0, help="事件之间的间隔（秒）")
    parser.add_argument("--event-id", type=int, default=None, help="只刷新指定事件")
    args = parser.parse_args()

    Base.metadata.create_all(engine)
    now = _utcnow()
    with SessionLocal() as db:
        if args.event_id is not None:
            event = db.get(Event, args.event_id)
            if event is None:
                print(f"事件不存在：{args.event_id}")
                return 1
            rows = [(event, latest_metric(db, event.id, now))]
        else:
            events = db.execute(select(Event)).scalars().all()
            rows = [(event, latest_metric(db, event.id, now)) for event in events]
            rows.sort(key=lambda item: (item[1].heat if item[1] else 0), reverse=True)
            rows = rows[: max(0, args.limit)]

        if not rows:
            print("数据库里没有事件，请先运行 scripts/seed_demo.py 或采集一次数据。")
            return 0

        for index, (event, _metric) in enumerate(rows):
            if index and args.delay > 0:
                time.sleep(args.delay)
            print("=" * 80)
            print(f"事件：{event.name} (id={event.id})")
            try:
                result = refresh_event_supply(db, event, pages=args.pages, now=now)
            except Exception as exc:
                db.rollback()
                print(f"刷新失败：{type(exc).__name__}: {exc}")
                continue
            print(json.dumps(result, ensure_ascii=False, indent=2))
        if rows:
            print("metrics recomputed:", compute_metrics(db, now=now))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
