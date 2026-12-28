import json

from sqlalchemy import select

from app.models import Account, Event, EventSource, Plan, RawItem, Recommendation, utcnow
from app.services.generate.llm import chat_json
from app.services.recommend.scoring import latest_metric
from app.services.supply.store import latest_supply

SYSTEM_PROMPT = """你是一个短视频选题策划助手。只能依据用户提供的证据包作答，不得编造热点或数据。
输出必须是 JSON，包含字段：titles(数组，3个标题候选), angle(切入角度), hook(前3秒钩子),
storyboard(数组，每项{seq,shot,duration,subtitle}), risk(数组，风险提示), quality(对象：relevance/novelty/actionability/factuality，0-100)。"""


def build_evidence(db, rec: Recommendation) -> dict:
    event = db.get(Event, rec.event_id)
    account = db.get(Account, rec.account_id)
    metric = latest_metric(db, rec.event_id)
    sources = db.execute(
        select(RawItem, EventSource)
        .join(EventSource, EventSource.raw_item_id == RawItem.id)
        .where(EventSource.event_id == rec.event_id)
        .order_by(RawItem.heat_value.desc())
        .limit(5)
    ).all()
    return {
        "event": {
            "id": event.id,
            "name": event.name,
            "summary": event.summary,
            "phase": event.phase,
        },
        "metric": {
            "heat": metric.heat if metric else None,
            "heat_growth_24h": metric.heat_growth_24h if metric else None,
            "supply_24h": metric.supply_24h if metric else None,
            "head_concentration": metric.head_concentration if metric else None,
            "boi": metric.boi if metric else None,
        },
        "account": {
            "name": account.name if account else None,
            "domain": account.domain if account else None,
            "formats": account.formats if account else None,
        },
        "supply": latest_supply(db, rec.event_id, include_works=True),
        "sources": [
            {"platform": raw.platform, "title": raw.title, "url": raw.url, "heat": raw.heat_value}
            for raw, _ in sources
        ],
    }


def _template_plan(evidence: dict) -> dict:
    """没有 LLM key 时的占位结果，保证接口永远有合法 JSON。"""
    ev = evidence["event"]["name"]
    return {
        "titles": [
            f"{ev}，我替你拆了一遍",
            f"关于{ev}，三点说清楚",
            f"{ev}：真正值得做的是什么",
        ],
        "angle": f"从「{ev}」切入，结合账号定位给出可落地的差异化角度。",
        "hook": "0-2 秒用强对比画面抛出问题，2-3 秒给出悬念。",
        "storyboard": [
            {"seq": i + 1, "shot": f"分镜 {i + 1}：围绕事件核心画面展开", "duration": "4s", "subtitle": ""}
            for i in range(6)
        ],
        "risk": ["示例数据，未接入真实大模型，请配置 LLM_API_KEY 后重新生成。"],
        "quality": {"relevance": 0, "novelty": 0, "actionability": 0, "factuality": 0},
    }


def generate_plan(db, rec: Recommendation) -> Plan:
    evidence = build_evidence(db, rec)
    data = chat_json(
        SYSTEM_PROMPT,
        "证据包如下，请严格据此生成选题方案：\n" + json.dumps(evidence, ensure_ascii=False),
    )
    model = "stub-template"
    if not isinstance(data, dict) or "titles" not in data:
        data = _template_plan(evidence)
    else:
        model = "llm"

    plan = Plan(
        recommendation_id=rec.id,
        titles=data.get("titles") or [],
        angle=data.get("angle") or "",
        hook=data.get("hook") or "",
        storyboard=data.get("storyboard") or [],
        evidence=evidence,
        quality=data.get("quality") or {},
        risk=data.get("risk") or [],
        model=model,
        prompt_version="v1",
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan
