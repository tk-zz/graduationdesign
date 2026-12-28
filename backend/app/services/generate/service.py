import json

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from app.models import Account, Event, EventSource, Plan, RawItem, Recommendation
from app.services.generate.llm import chat_json
from app.services.recommend.scoring import latest_metric
from app.services.supply.store import latest_supply

SYSTEM_PROMPT = """你是一个短视频选题策划助手。只能依据用户提供的证据包作答，不得编造热点或数据。
输出必须是 JSON，包含字段：
- titles：数组，恰好 3 个标题候选
- angle：切入角度
- hook：前 3 秒钩子
- storyboard：数组，恰好 6 项，每项 {seq, shot, duration, subtitle, evidence_ids}
- risk：数组，风险提示
- quality：对象 {relevance, novelty, actionability, factuality}，0-100
- citations：数组，每项 {claim, evidence_ids}
- evidence_ids：数组，整体引用的证据 ID

所有 evidence_ids 只能从证据包中已有的 evidence_id 里选择，不能编造；
每条 citation 和每个 storyboard 项都必须至少引用一个有效的 evidence_id。
证据包没有可用证据时，相关数组留空。"""


class StoryboardItem(BaseModel):
    model_config = ConfigDict(extra="allow")

    seq: int
    shot: str
    duration: str
    subtitle: str = ""
    evidence_ids: list[str] = Field(default_factory=list)


class Citation(BaseModel):
    model_config = ConfigDict(extra="allow")

    claim: str = Field(min_length=1)
    evidence_ids: list[str] = Field(default_factory=list)


class Quality(BaseModel):
    model_config = ConfigDict(extra="allow")

    relevance: float = Field(ge=0, le=100)
    novelty: float = Field(ge=0, le=100)
    actionability: float = Field(ge=0, le=100)
    factuality: float = Field(ge=0, le=100)


class PlanOutput(BaseModel):
    model_config = ConfigDict(extra="allow")

    titles: list[str]
    angle: str
    hook: str
    storyboard: list[StoryboardItem]
    risk: list[str] = Field(default_factory=list)
    quality: Quality
    citations: list[Citation] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)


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
            "evidence_id": f"event:{event.id}",
            "name": event.name,
            "summary": event.summary,
            "phase": event.phase,
        },
        "metric": {
            "evidence_id": f"metric:{event.id}",
            "heat": metric.heat if metric else None,
            "heat_growth_24h": metric.heat_growth_24h if metric else None,
            "supply_24h": metric.supply_24h if metric else None,
            "head_concentration": metric.head_concentration if metric else None,
            "boi": metric.boi if metric else None,
        },
        "account": {
            "evidence_id": f"account:{account.id}" if account else None,
            "name": account.name if account else None,
            "domain": account.domain if account else None,
            "formats": account.formats if account else None,
        },
        "supply": latest_supply(db, rec.event_id, include_works=True),
        "sources": [
            {
                "evidence_id": f"source:{raw.id}",
                "platform": raw.platform,
                "title": raw.title,
                "url": raw.url,
                "heat": raw.heat_value,
            }
            for raw, _ in sources
        ],
    }


def _valid_evidence_ids(evidence: dict) -> set[str]:
    ids: set[str] = set()
    for key in ("event", "metric", "account"):
        obj = evidence.get(key)
        if isinstance(obj, dict) and obj.get("evidence_id"):
            ids.add(str(obj["evidence_id"]))
    for source in evidence.get("sources") or []:
        if source.get("evidence_id"):
            ids.add(str(source["evidence_id"]))
    supply = evidence.get("supply") or {}
    for work in supply.get("top_works") or []:
        if work.get("evidence_id"):
            ids.add(str(work["evidence_id"]))
    return ids


def _template_citations(evidence: dict) -> list[dict]:
    citations: list[dict] = []
    event = evidence.get("event") or {}
    if event.get("evidence_id"):
        citations.append(
            {
                "claim": f"围绕事件「{event.get('name', '')}」生成选题",
                "evidence_ids": [event["evidence_id"]],
            }
        )
    sources = evidence.get("sources") or []
    for source in sources[:2]:
        if source.get("evidence_id"):
            citations.append(
                {
                    "claim": f"参考资料：{source.get('title', '')}",
                    "evidence_ids": [source["evidence_id"]],
                }
            )
    supply_works = (evidence.get("supply") or {}).get("top_works") or []
    for work in supply_works[:2]:
        if work.get("evidence_id"):
            citations.append(
                {
                    "claim": f"同题材作品：{work.get('title', '')}",
                    "evidence_ids": [work["evidence_id"]],
                }
            )
    return citations


def _template_plan(evidence: dict) -> dict:
    """没有 LLM 可用时的占位结果，保证接口永远有合法且带引用的 JSON。"""
    ev = evidence["event"]["name"]
    event_id = evidence["event"].get("evidence_id")
    sources = evidence.get("sources") or []
    source_ids = [s["evidence_id"] for s in sources[:2] if s.get("evidence_id")]
    base_ids = [i for i in [event_id, *source_ids] if i]
    citations = _template_citations(evidence)
    evidence_ids = sorted(
        {eid for citation in citations for eid in citation["evidence_ids"]}
    )
    return {
        "titles": [
            f"{ev}，我替你拆了一遍",
            f"关于{ev}，三点说清楚",
            f"{ev}：真正值得做的是什么",
        ],
        "angle": f"从「{ev}」切入，结合账号定位给出可落地的差异化角度。",
        "hook": "0-2 秒用强对比画面抛出问题，2-3 秒给出悬念。",
        "storyboard": [
            {
                "seq": i + 1,
                "shot": f"分镜 {i + 1}：围绕事件核心画面展开",
                "duration": "4s",
                "subtitle": "",
                "evidence_ids": base_ids,
            }
            for i in range(6)
        ],
        "risk": ["示例数据，未接入真实大模型，请配置 LLM_API_KEY 后重新生成。"],
        "quality": {"relevance": 0, "novelty": 0, "actionability": 0, "factuality": 0},
        "citations": citations,
        "evidence_ids": evidence_ids,
    }


def validate_plan_data(data: dict, valid_ids: set[str]) -> PlanOutput:
    plan = PlanOutput.model_validate(data)
    if len(plan.titles) != 3:
        raise ValueError("titles 必须恰好有 3 个")
    if any(not title.strip() for title in plan.titles):
        raise ValueError("titles 不能包含空标题")
    if not plan.angle.strip() or not plan.hook.strip():
        raise ValueError("angle 和 hook 不能为空")
    if len(plan.storyboard) != 6:
        raise ValueError("storyboard 必须恰好有 6 项")
    if any(not item.shot.strip() for item in plan.storyboard):
        raise ValueError("storyboard 的 shot 不能为空")

    def ensure_known(ids: list[str], label: str) -> None:
        unknown = sorted(set(ids) - valid_ids)
        if unknown:
            raise ValueError(f"{label} 引用了不存在的 evidence_id: {unknown}")

    ensure_known(plan.evidence_ids, "evidence_ids")
    for item in plan.storyboard:
        ensure_known(item.evidence_ids, f"storyboard[{item.seq}].evidence_ids")
    for citation in plan.citations:
        if not citation.evidence_ids:
            raise ValueError("每条 citation 至少需要引用一个 evidence_id")
        ensure_known(citation.evidence_ids, "citation.evidence_ids")

    if valid_ids:
        if not plan.citations:
            raise ValueError("存在可用证据时 citations 不能为空")
        if any(not item.evidence_ids for item in plan.storyboard):
            raise ValueError("存在可用证据时每个 storyboard 项都需要 evidence_ids")

    used = set(plan.evidence_ids)
    for item in plan.storyboard:
        used.update(item.evidence_ids)
    for citation in plan.citations:
        used.update(citation.evidence_ids)
    plan.evidence_ids = sorted(used)
    return plan


def generate_plan(db, rec: Recommendation) -> Plan:
    evidence = build_evidence(db, rec)
    valid_ids = _valid_evidence_ids(evidence)
    base_prompt = (
        "证据包如下，请严格据此生成选题方案：\n"
        + json.dumps(evidence, ensure_ascii=False)
        + "\n\n只能使用以下 evidence_id（不要编造新的）："
        + json.dumps(sorted(valid_ids), ensure_ascii=False)
    )

    data: dict | None = None
    last_error = ""
    for _ in range(2):
        prompt = base_prompt
        if last_error:
            prompt += (
                "\n\n上一次输出未通过校验："
                + last_error
                + "\n请只返回修正后的严格 JSON。"
            )
        raw = chat_json(SYSTEM_PROMPT, prompt, temperature=0.2)
        if not isinstance(raw, dict):
            break
        try:
            data = validate_plan_data(raw, valid_ids).model_dump()
            break
        except Exception as exc:  # Pydantic ValidationError 也在这里转换为重试
            last_error = str(exc)

    model = "llm"
    if data is None:
        data = validate_plan_data(_template_plan(evidence), valid_ids).model_dump()
        model = "stub-template"

    stored_evidence = dict(evidence)
    stored_evidence["citations"] = data.get("citations", [])
    stored_evidence["evidence_ids"] = data.get("evidence_ids", [])

    plan = Plan(
        recommendation_id=rec.id,
        titles=data.get("titles") or [],
        angle=data.get("angle") or "",
        hook=data.get("hook") or "",
        storyboard=data.get("storyboard") or [],
        evidence=stored_evidence,
        quality=data.get("quality") or {},
        risk=data.get("risk") or [],
        model=model,
        prompt_version="v2",
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan
