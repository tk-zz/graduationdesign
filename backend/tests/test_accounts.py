from fastapi.testclient import TestClient

from app.db.base import Base
from app.db.session import engine
from app.main import app


def _reset() -> None:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


def test_account_works_and_derived_tags() -> None:
    _reset()
    with TestClient(app) as client:
        account = client.post(
            "/api/accounts",
            json={"name": "测试账号", "domain": "美食探店"},
        ).json()
        account_id = account["id"]

        created = client.post(
            f"/api/accounts/{account_id}/works",
            json=[
                {"title": "美食探店｜菜市场早餐", "views": 1000, "likes": 50},
                {"title": "美食探店：路边摊隐藏吃法", "views": 2000, "likes": 80},
                {"title": "美食探店｜菜市场早餐", "views": 1, "likes": 1},
            ],
        )
        assert created.status_code == 200
        body = created.json()
        assert body["added"] == 2
        assert body["skipped"] == 1
        assert "美食探店" in body["derived_tags"]
        assert len(body["works"]) == 2

        works = client.get(f"/api/accounts/{account_id}/works").json()
        assert len(works) == 2

        profile = client.get(f"/api/accounts/{account_id}").json()["profile_json"]
        assert "美食探店" in profile["derived_tags"]

        deleted = client.delete(f"/api/accounts/{account_id}/works/{works[0]['id']}")
        assert deleted.status_code == 200
        assert len(client.get(f"/api/accounts/{account_id}/works").json()) == 1
