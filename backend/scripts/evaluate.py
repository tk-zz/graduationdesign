"""运行第一版回溯式离线评估。

先回填历史指标：
    python scripts/backfill_metrics.py --hours 48 --reset
再运行：
    python scripts/evaluate.py --account-id 1 --horizon-hours 24
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select  # noqa: E402

from app.db.base import Base  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
from app.models import Account  # noqa: E402
from app.services.evaluate.backtest import evaluate_recommendations  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="回溯式评估推荐效果")
    parser.add_argument("--account-id", type=int, default=None)
    parser.add_argument("--horizon-hours", type=int, default=24)
    parser.add_argument("--top-k", type=int, default=4)
    args = parser.parse_args()

    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if args.account_id is not None:
            account = db.get(Account, args.account_id)
        else:
            account = db.execute(select(Account)).scalars().first()
        if account is None:
            print("没有账号，请先运行 scripts/seed_demo.py 或创建账号。")
            return 1
        result = evaluate_recommendations(
            db,
            account,
            horizon_hours=args.horizon_hours,
            top_k=args.top_k,
        )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
