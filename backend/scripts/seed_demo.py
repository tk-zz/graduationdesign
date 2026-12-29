import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select  # noqa: E402

from app.api.routes.accounts import _refresh_derived_tags  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
from app.models import Account, AccountWork, Plan, Recommendation, utcnow  # noqa: E402
from app.services.collector.mock import MockCollector  # noqa: E402
from app.services.generate.service import generate_plan  # noqa: E402
from app.services.pipeline import run_pipeline  # noqa: E402
from app.services.recommend.scoring import recommend_for_account  # noqa: E402


DEMO_ACCOUNTS = [
    {
        "name": "小城食记",
        "fields": {
            "name": "小城食记",
            "domain": "美食探店",
            "formats": ["竖屏", "60-90s"],
            "duration_s": 75,
            "posting_window": "18:00-21:00",
            "followers": 128000,
            "avg_views": 82000,
            "profile_json": {
                "tags": ["美食", "探店", "菜市场", "早餐", "铁锅炖", "路边摊", "烟火气"],
                "tier": "尾部",
            },
        },
        "works": [
            ("美食探店 菜市场早餐", 12000, 800, 2),
            ("美食探店 路边摊隐藏吃法", 9000, 600, 5),
            ("降温天 跑了6家店 找一碗最烫的汤", 180000, 12000, 7),
            ("铁锅炖 排队两小时 值不值", 630000, 42000, 10),
            ("小城早餐店 5块钱吃到扶墙", 82000, 5200, 14),
            ("菜市场 烟火气 拍成诗", 46000, 2800, 21),
        ],
    },
    {
        "name": "数码观察",
        "fields": {
            "name": "数码观察",
            "domain": "数码测评",
            "formats": ["横屏", "3-5分钟"],
            "duration_s": 180,
            "posting_window": "12:00-14:00",
            "followers": 56000,
            "avg_views": 41000,
            "profile_json": {"tags": ["AI", "数码", "手机", "科技", "赛博", "测评"]},
        },
        "works": [
            ("AI 生成年画 到底像不像年画", 93000, 4200, 1),
            ("赛博春联 生成实测 年味还是赛博味", 61000, 2800, 4),
            ("三款手机 降温实测", 210000, 9000, 8),
            ("数码产品开箱 这个细节很意外", 38000, 1600, 12),
        ],
    },
    {
        "name": "剧情研究所",
        "fields": {
            "name": "剧情研究所",
            "domain": "剧情解说",
            "formats": ["横屏", "60-90s"],
            "duration_s": 90,
            "posting_window": "19:00-22:00",
            "followers": 87000,
            "avg_views": 51000,
            "profile_json": {"tags": ["剧情", "电影", "综艺", "短剧", "名场面"]},
        },
        "works": [
            ("春节档 电影预售 哪部值得看", 120000, 6000, 2),
            ("某综艺 名场面 为什么好笑", 88000, 4400, 5),
            ("短剧 反转套路", 45000, 2100, 9),
            ("电影散场后 三分钟 我最想聊这个", 33000, 1500, 16),
        ],
    },
]


def _ensure_account(db, spec: dict) -> Account:
    account = db.execute(
        select(Account).where(Account.name == spec["name"])
    ).scalar_one_or_none()
    if account is None:
        account = Account(**spec["fields"])
        db.add(account)
        db.commit()
        db.refresh(account)

    has_works = db.execute(
        select(AccountWork.id)
        .where(AccountWork.account_id == account.id)
        .limit(1)
    ).scalar_one_or_none()
    if has_works is None:
        now = utcnow()
        for title, views, likes, days_ago in spec["works"]:
            db.add(
                AccountWork(
                    account_id=account.id,
                    title=title,
                    views=views,
                    likes=likes,
                    published_at=now - timedelta(days=days_ago),
                )
            )
        db.flush()

    _refresh_derived_tags(db, account)
    db.commit()
    db.refresh(account)
    return account


def main() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        accounts = [_ensure_account(db, spec) for spec in DEMO_ACCOUNTS]
        account = accounts[0]
        print("accounts:", [item.name for item in accounts])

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
