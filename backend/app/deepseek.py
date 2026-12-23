"""DeepSeek 流式客户端(OpenAI 兼容协议),解析 content 与 reasoning_content 增量。"""
import json
from collections.abc import AsyncIterator

import httpx

from .config import get_settings


class UpstreamError(RuntimeError):
    """上游 DeepSeek 调用失败,消息可直接展示给用户。"""


async def stream_chat(
    messages: list[dict],
    model: str,
    enable_thinking: bool,
) -> AsyncIterator[tuple[str | None, str | None]]:
    """逐块产出 (reasoning_delta, content_delta)。"""
    settings = get_settings()
    if not settings.deepseek_api_key:
        raise UpstreamError(
            "尚未配置 DEEPSEEK_API_KEY,请编辑仓库根目录的 .env 文件后重启后端"
        )

    payload: dict = {"model": model, "messages": messages, "stream": True}
    # deepseek-chat 通过 thinking 参数开启深度思考;deepseek-reasoner 本身即思考模型
    if enable_thinking and model == "deepseek-chat":
        payload["thinking"] = {"type": "enabled"}

    timeout = httpx.Timeout(15.0, read=300.0)
    url = settings.deepseek_base_url.rstrip("/") + "/chat/completions"
    headers = {"Authorization": f"Bearer {settings.deepseek_api_key}"}

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream("POST", url, headers=headers, json=payload) as resp:
                if resp.status_code != 200:
                    body = (await resp.aread()).decode("utf-8", "ignore")[:300]
                    raise UpstreamError(f"DeepSeek 返回 {resp.status_code}:{body}")
                async for line in resp.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        return
                    try:
                        obj = json.loads(data)
                    except json.JSONDecodeError:
                        continue
                    choices = obj.get("choices") or []
                    if not choices:
                        continue
                    delta = choices[0].get("delta") or {}
                    reasoning = delta.get("reasoning_content")
                    content = delta.get("content")
                    if reasoning or content:
                        yield reasoning, content
    except httpx.HTTPError as exc:
        raise UpstreamError(f"无法连接 DeepSeek:{exc.__class__.__name__}") from exc
