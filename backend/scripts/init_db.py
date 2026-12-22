import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select  # noqa: E402

from app.db.base import Base  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
from app.models import Account  # noqa: E402


def main() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        existing = db.execute(select(Account)).scalars().first()
        if existing is None:
            db.add(
                Account(
                    name="小城食记",
                    domain="美食探店",
                    formats=["竖屏", "60-90s"],
                    duration_s=75,
                    posting_window="18:00-21:00",
                    followers=128000,
                    avg_views=82000,
                    profile_json={
                        "tags": ["美食", "探店", "菜市场", "早餐", "铁锅炖", "路边摊", "烟火气"],
                        "tier": "尾部",
                    },
                )
            )
            db.commit()
            print("seeded account: 小城食记")
        else:
            print("account already exists:", existing.name)
    print("tables created / init done")


if __name__ == "__main__":
    main()
