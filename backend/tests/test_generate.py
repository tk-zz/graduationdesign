import pytest

from app.services.generate.service import validate_plan_data


def _payload() -> dict:
    return {
        "titles": ["标题一", "标题二", "标题三"],
        "angle": "切入角度",
        "hook": "前三秒钩子",
        "storyboard": [
            {
                "seq": i + 1,
                "shot": f"分镜 {i + 1}",
                "duration": "4s",
                "subtitle": "",
                "evidence_ids": ["event:1"],
            }
            for i in range(6)
        ],
        "risk": [],
        "quality": {
            "relevance": 80,
            "novelty": 70,
            "actionability": 60,
            "factuality": 90,
        },
        "citations": [{"claim": "事件依据", "evidence_ids": ["event:1"]}],
        "evidence_ids": ["event:1"],
    }


def test_validate_plan_data_accepts_valid_citations() -> None:
    plan = validate_plan_data(_payload(), {"event:1"})
    assert plan.evidence_ids == ["event:1"]
    assert plan.storyboard[0].evidence_ids == ["event:1"]


def test_validate_plan_data_rejects_unknown_evidence_id() -> None:
    payload = _payload()
    payload["citations"][0]["evidence_ids"] = ["source:999"]
    with pytest.raises(ValueError):
        validate_plan_data(payload, {"event:1"})


def test_validate_plan_data_requires_citations_when_evidence_exists() -> None:
    payload = _payload()
    payload["citations"] = []
    with pytest.raises(ValueError):
        validate_plan_data(payload, {"event:1"})
