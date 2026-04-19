from __future__ import annotations

import asyncio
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
_RETRYABLE_STATUS_CODES = {408, 429, 500, 502, 503, 504}


def _retry_delay_s(attempt: int) -> float:
    # Small exponential backoff to absorb transient upstream spikes.
    return min(6.0, 0.8 * (2 ** attempt))


async def _post_chat_completion_with_retry(
    *,
    url: str,
    headers: dict[str, str],
    payload: dict[str, Any],
    timeout_s: float,
    max_retries: int = 2,
) -> dict[str, Any]:
    last_error: Exception | None = None
    for attempt in range(max_retries + 1):
        try:
            async with httpx.AsyncClient(timeout=timeout_s) as client:
                r = await client.post(url, headers=headers, json=payload)
            if r.status_code in _RETRYABLE_STATUS_CODES and attempt < max_retries:
                await asyncio.sleep(_retry_delay_s(attempt))
                continue
            if r.status_code >= 400:
                raise LlmError(f"LLM请求失败：HTTP {r.status_code}：{r.text[:500]}")
            try:
                return r.json()
            except Exception as e:
                raise LlmError(f"LLM响应不是合法JSON：{e}")
        except (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError) as e:
            last_error = e
            if attempt < max_retries:
                await asyncio.sleep(_retry_delay_s(attempt))
                continue
            raise LlmError(
                f"LLM请求超时或网络异常（{e.__class__.__name__}），已重试{max_retries + 1}次，请稍后重试。"
            )
        except httpx.HTTPError as e:
            last_error = e
            raise LlmError(f"LLM请求异常：{e.__class__.__name__}: {e}")

    if last_error is not None:
        raise LlmError(f"LLM请求失败：{last_error.__class__.__name__}: {last_error}")
    raise LlmError("LLM请求失败：未知错误")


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


async def chat_completion_json(*, system: str, user: str, timeout_s: float = 90.0) -> dict[str, Any]:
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

    data = await _post_chat_completion_with_retry(
        url=url,
        headers=headers,
        payload=payload,
        timeout_s=timeout_s,
    )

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


async def chat_completion_text(*, system: str, user: str, timeout_s: float = 90.0) -> str:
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

    data = await _post_chat_completion_with_retry(
        url=url,
        headers=headers,
        payload=payload,
        timeout_s=timeout_s,
    )

    try:
        content = data["choices"][0]["message"]["content"]
    except Exception as e:
        raise LlmError(f"LLM响应格式异常：{e}")

    if not isinstance(content, str) or not content.strip():
        raise LlmError("LLM返回内容为空")

    content = _THINK_RE.sub("", content).strip()
    return content
