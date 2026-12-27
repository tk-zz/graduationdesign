"""探测 B 站公开搜索结果能否支撑“供给”指标。

用法：
    python scripts/probe_supply.py --limit 3 --pages 2

脚本只读数据库列出当前事件，再访问 B 站公开搜索接口，不写数据库、
不改变 BOI 口径；用于验证“新增作品数 / 头部集中度”的数据可得性。
"""

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select  # noqa: E402

from app.db.session import SessionLocal  # noqa: E402
from app.models import Event  # noqa: E402
from app.services.recommend.scoring import latest_metric  # noqa: E402
from app.services.supply.bilibili import probe_event  # noqa: E402


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def main() -> int:
    parser = argparse.ArgumentParser(description="探测 B 站供给数据是否可得")
    parser.add_argument("--limit", type=int, default=3, help="最多探测多少个事件")
    parser.add_argument("--pages", type=int, default=2, help="每个关键词取几页搜索结果")
    parser.add_argument("--delay", type=float, default=1.0, help="每个事件之间的间隔（秒）")
    args = parser.parse_args()

    now = _utcnow()
    with SessionLocal() as db:
        events = db.execute(select(Event)).scalars().all()
        rows = []
        for event in events:
            rows.append((event, latest_metric(db, event.id, now)))
        rows.sort(key=lambda item: (item[1].heat if item[1] else 0), reverse=True)
        rows = rows[: max(0, args.limit)]

    if not rows:
        print("数据库里没有事件，请先运行 scripts/seed_demo.py 或采集一次数据。")
        return 0

    for index, (event, metric) in enumerate(rows):
        if index and args.delay > 0:
            time.sleep(args.delay)
        print("=" * 80)
        print(f"事件：{event.name} | phase={event.phase} | heat={metric.heat if metric else None}")
        try:
            result = probe_event(event.name, pages=args.pages, now=now)
        except Exception as exc:  # 探测脚本需要继续处理下一个事件
            print(f"探测失败：{type(exc).__name__}: {exc}")
            continue
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
