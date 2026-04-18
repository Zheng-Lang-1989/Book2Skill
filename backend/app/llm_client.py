from __future__ import annotations

import json
import re
from typing import Any

import httpx

from app.config import settings


class LlmError(RuntimeError):
    pass


def llm_enabled() -> bool:
    return bool((settings.llm_api_key or "").strip())


_THINK_RE = re.compile(r"<think>[\s\S]*?</think>", re.IGNORECASE)
_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


def _extract_first_json_object(text: str) -> str | None:
    """
    Best-effort extraction of the first top-level JSON object from a string.
    Handles leading/trailing noise (e.g. thinking tags, code fences).
    """
    if not text:
        return None
    s = text.strip()
    s = _THINK_RE.sub("", s).strip()
    s = _FENCE_RE.sub("", s).strip()

    # quick path
    if s.startswith("{") and s.endswith("}"):
        return s

    # scan for first balanced {...}
    start = s.find("{")
    if start < 0:
        return None
    depth = 0
    in_str = False
    esc = False
    for i in range(start, len(s)):
        ch = s[i]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        else:
            if ch == '"':
                in_str = True
                continue
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return s[start : i + 1].strip()
    return None


async def chat_completion_json(*, system: str, user: str, timeout_s: float = 60.0) -> dict[str, Any]:
    """
    OpenAI-compatible Chat Completions API (best-effort).
    Returns the decoded JSON object from the model output.
    """
    base = (settings.llm_base_url or "").rstrip("/")
    if not base:
        raise LlmError("LLM_BASE_URL未配置")
    if not (settings.llm_api_key or "").strip():
        raise LlmError("LLM_API_KEY未配置")
    model = (settings.llm_model or "").strip()
    if not model:
        raise LlmError("LLM_MODEL未配置")

    url = f"{base}/chat/completions"
    headers = {"Authorization": f"Bearer {settings.llm_api_key}"}
    payload = {
        "model": model,
        "temperature": 0.2,
        # NOTE: Some OpenAI-compatible providers don't support response_format.
        # We enforce JSON via prompting and then extract/parse defensively.
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }

    async with httpx.AsyncClient(timeout=timeout_s) as client:
        r = await client.post(url, headers=headers, json=payload)
        if r.status_code >= 400:
            raise LlmError(f"LLM请求失败：HTTP {r.status_code}：{r.text[:500]}")
        data = r.json()

    try:
        content = data["choices"][0]["message"]["content"]
    except Exception as e:
        raise LlmError(f"LLM响应格式异常：{e}")

    if not isinstance(content, str) or not content.strip():
        raise LlmError("LLM返回内容为空")

    extracted = _extract_first_json_object(content)
    if not extracted:
        raise LlmError(f"LLM返回的JSON无法解析：未找到JSON对象。原始输出前200字符：{content.strip()[:200]}")

    try:
        return json.loads(extracted)
    except Exception as e:
        raise LlmError(
            f"LLM返回的JSON无法解析：{e}。提取到的JSON前200字符：{extracted[:200]}"
        )


async def chat_completion_text(*, system: str, user: str, timeout_s: float = 60.0) -> str:
    """
    OpenAI-compatible Chat Completions API (best-effort).
    Returns raw assistant content as text (with <think> stripped).
    """
    base = (settings.llm_base_url or "").rstrip("/")
    if not base:
        raise LlmError("LLM_BASE_URL未配置")
    if not (settings.llm_api_key or "").strip():
        raise LlmError("LLM_API_KEY未配置")
    model = (settings.llm_model or "").strip()
    if not model:
        raise LlmError("LLM_MODEL未配置")

    url = f"{base}/chat/completions"
    headers = {"Authorization": f"Bearer {settings.llm_api_key}"}
    payload = {
        "model": model,
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }

    async with httpx.AsyncClient(timeout=timeout_s) as client:
        r = await client.post(url, headers=headers, json=payload)
        if r.status_code >= 400:
            raise LlmError(f"LLM请求失败：HTTP {r.status_code}：{r.text[:500]}")
        data = r.json()

    try:
        content = data["choices"][0]["message"]["content"]
    except Exception as e:
        raise LlmError(f"LLM响应格式异常：{e}")

    if not isinstance(content, str) or not content.strip():
        raise LlmError("LLM返回内容为空")

    content = _THINK_RE.sub("", content).strip()
    return content
