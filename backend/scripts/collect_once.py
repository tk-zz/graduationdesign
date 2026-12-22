"""独立采集入口：不启动 FastAPI 也能跑一次「采集 → 事件 → 指标」，并记录日志。

用法：
    python scripts/collect_once.py                 # 默认抓微博
    python scripts/collect_once.py --platform mock # 用演示数据跑通流程
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.base import Base  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
from app.services.collector.mock import MockCollector  # noqa: E402
from app.services.collector.weibo import WeiboHotCollector  # noqa: E402
from app.services.pipeline import run_pipeline  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="采集一次热搜并计算指标")
    parser.add_argument("--platform", default="weibo", choices=["weibo", "mock"])
    args = parser.parse_args()

    Base.metadata.create_all(engine)
    collector = MockCollector() if args.platform == "mock" else WeiboHotCollector()

    with SessionLocal() as db:
        result = run_pipeline(db, collector)

    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(
        f"[{ts}] platform={args.platform} status={result['status']} "
        f"raw_items={result['raw_items']} new_events={result['new_events']} "
        f"metrics={result['metrics']} duration_ms={result['duration_ms']}"
        + (f" message={result['message']}" if result["message"] else "")
    )
    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
