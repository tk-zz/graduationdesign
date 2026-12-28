"""把 4 个核心接口的真实响应写成 JSON 示例，作为前后端契约。"""

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("SCHEDULER_ENABLED", "false")
os.environ.setdefault("DATABASE_URL", "sqlite:///./data/examples.db")

from fastapi.testclient import TestClient  # noqa: E402

from app.db.base import Base  # noqa: E402
from app.db.session import engine  # noqa: E402
from app.main import app  # noqa: E402


def main() -> None:
    out_dir = ROOT / "docs" / "api-examples"
    out_dir.mkdir(parents=True, exist_ok=True)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with TestClient(app) as client:
        client.post("/api/pipeline/run", params={"platform": "mock"})
        events = client.get("/api/events").json()
        (out_dir / "events_list.json").write_text(
            json.dumps(events, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        event_detail = client.get(f"/api/events/{events[0]['id']}").json()
        (out_dir / "event_detail.json").write_text(
            json.dumps(event_detail, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        acc = client.post(
            "/api/accounts",
            json={
                "name": "小城食记",
                "domain": "美食探店",
                "formats": ["竖屏", "60-90s"],
                "profile_json": {"tags": ["美食", "探店", "菜市场", "早餐", "铁锅炖", "路边摊", "烟火气"]},
            },
        ).json()
        recs = client.post(
            "/api/recommendations", json={"account_id": acc["id"], "top_k": 4}
        ).json()
        (out_dir / "recommendations.json").write_text(
            json.dumps(recs, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        plan = client.post(
            "/api/plans", json={"recommendation_id": recs["items"][0]["id"]}
        ).json()
        (out_dir / "plan.json").write_text(
            json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        works = client.post(
            f"/api/accounts/{acc['id']}/works",
            json=[
                {"title": "美食探店｜菜市场早餐", "views": 12000, "likes": 800},
                {"title": "美食探店：路边摊隐藏吃法", "views": 9000, "likes": 600},
            ],
        ).json()
        (out_dir / "account_works.json").write_text(
            json.dumps(works, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        feedback = client.post(
            f"/api/plans/{plan['id']}/feedback",
            json={"action": "accept", "note": "方向可用"},
        ).json()
        (out_dir / "feedback.json").write_text(
            json.dumps(feedback, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    print("written:", sorted(p.name for p in out_dir.glob("*.json")))


if __name__ == "__main__":
    main()
