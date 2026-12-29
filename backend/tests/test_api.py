from fastapi.testclient import TestClient

from app.db.base import Base
from app.db.session import engine
from app.main import app


def _reset() -> None:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


def test_unknown_platform_returns_400() -> None:
    with TestClient(app) as client:
        res = client.post("/api/pipeline/run", params={"platform": "unknown"})
        assert res.status_code == 400


def test_pipeline_events_recommend_plan() -> None:
    _reset()
    with TestClient(app) as client:
        assert client.get("/api/health").json()["status"] == "ok"

        res = client.post("/api/pipeline/run", params={"platform": "mock"})
        assert res.status_code == 200
        data = res.json()
        assert data["raw_items"] > 0
        assert data["new_events"] > 0
        assert data["metrics"] > 0

        logs = client.get("/api/pipeline/logs").json()
        assert len(logs) == 1 and logs[0]["status"] == "ok"

        stats = client.get("/api/stats").json()
        assert stats["raw_items"] > 0 and stats["events"] > 0
        assert stats["daily_raw"]

        events = client.get("/api/events").json()
        assert len(events) > 0
        assert events[0]["metric"] is not None
        assert events[0]["sparkline"]
        assert events[0]["sparkline"][-1]["heat"] == events[0]["metric"]["heat"]

        detail = client.get(f"/api/events/{events[0]['id']}").json()
        assert "sources" in detail and "metric_history" in detail
        assert detail["supply"]["available"] is False
        supply = client.get(f"/api/events/{events[0]['id']}/supply").json()
        assert supply["available"] is False

        acc = client.post(
            "/api/accounts",
            json={
                "name": "小城食记",
                "domain": "美食探店",
                "formats": ["竖屏", "60-90s"],
                "profile_json": {"tags": ["美食探店", "本地生活", "烟火气"]},
            },
        )
        assert acc.status_code == 200
        account = acc.json()

        rec = client.post(
            "/api/recommendations", json={"account_id": account["id"], "top_k": 4}
        )
        assert rec.status_code == 200
        items = rec.json()["items"]
        assert len(items) == 4
        assert items[0]["score"] >= items[-1]["score"]

        listed = client.get("/api/recommendations", params={"account_id": account["id"]}).json()
        assert listed["batch_id"] == rec.json()["batch_id"]

        plan = client.post("/api/plans", json={"recommendation_id": items[0]["id"]})
        assert plan.status_code == 200
        p = plan.json()
        assert len(p["titles"]) == 3
        assert len(p["storyboard"]) == 6
        assert p["model"] in ("llm", "stub-template")
        assert p["evidence"]["supply"]["available"] is False
        assert p["citations"] and p["evidence_ids"]

        fb = client.post(
            f"/api/plans/{p['id']}/feedback",
            json={"action": "accept", "note": "方向可用"},
        )
        assert fb.status_code == 200
        assert fb.json()["action"] == "accept"
        feedback = client.get(f"/api/plans/{p['id']}/feedback").json()
        assert len(feedback) == 1
        assert len(client.get(f"/api/plans/{p['id']}").json()["feedback"]) == 1

        evaluation = client.get(
            "/api/evaluation", params={"account_id": account["id"]}
        )
        assert evaluation.status_code == 200
        eval_data = evaluation.json()
        assert eval_data["account_id"] == account["id"]
        assert "aggregate" in eval_data and "windows" in eval_data
