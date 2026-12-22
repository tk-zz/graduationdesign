import json

import httpx

from app.core.config import get_settings


def chat_json(system: str, user: str, temperature: float = 0.4) -> dict | None:
    """OpenAI 兼容的 chat 接口，要求模型返回 JSON。未配置 key 或失败时返回 None。"""
    s = get_settings()
    if not s.llm_api_key:
        return None
    url = s.llm_base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": s.llm_model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": temperature,
        "response_format": {"type": "json_object"},
    }
    try:
        resp = httpx.post(
            url,
            headers={"Authorization": f"Bearer {s.llm_api_key}"},
            json=payload,
            timeout=45,
        )
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
        return json.loads(content)
    except Exception:
        return None
