import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select  # noqa: E402

from app.db.base import Base  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
from app.models import Account, Plan, Recommendation  # noqa: E402
from app.services.collector.mock import MockCollector  # noqa: E402
from app.services.generate.service import generate_plan  # noqa: E402
from app.services.pipeline import run_pipeline  # noqa: E402
from app.services.recommend.scoring import recommend_for_account  # noqa: E402


def main() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        account = db.execute(select(Account)).scalars().first()
        if account is None:
            account = Account(
                name="小城食记",
                domain="美食探店",
                formats=["竖屏", "60-90s"],
                duration_s=75,
                posting_window="18:00-21:00",
                followers=128000,
                avg_views=82000,
                profile_json={"tags": ["美食", "探店", "菜市场", "早餐", "铁锅炖", "路边摊", "烟火气"], "tier": "尾部"},
            )
            db.add(account)
            db.commit()
            db.refresh(account)

        result = run_pipeline(db, MockCollector())
        print("pipeline:", result)

        recs = recommend_for_account(db, account, top_k=4)
        print("recommendations:", len(recs))
        for r in recs:
            print(f"  #{r.rank} score={r.score} event_id={r.event_id}")

        if recs:
            plan = generate_plan(db, recs[0])
            print("plan:", plan.id, "model:", plan.model, "titles:", len(plan.titles or []))
        _ = (Recommendation, Plan)


if __name__ == "__main__":
    main()
