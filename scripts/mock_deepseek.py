"""DeepSeek 流式接口模拟器(OpenAI 兼容协议,含 reasoning_content)。

用途:在没有真实 API Key 时联调/演示整条流式链路。

    python scripts/mock_deepseek.py                # 监听 127.0.0.1:8124
    然后以 DEEPSEEK_BASE_URL=http://127.0.0.1:8124 DEEPSEEK_API_KEY=mock 启动后端。
"""
import json

import uvicorn
from fastapi import FastAPI, Request
from starlette.responses import StreamingResponse

app = FastAPI()


def _chunk(delta: dict) -> str:
    return f"data: {json.dumps({'choices': [{'delta': delta}]}, ensure_ascii=False)}\n\n"


@app.post("/chat/completions")
async def completions(request: Request):
    body = await request.json()
    model = body.get("model", "")
    thinking_on = model == "deepseek-reasoner" or (body.get("thinking") or {}).get("type") == "enabled"

    async def stream():
        if thinking_on:
            for piece in [
                "用户想验证流式链路。",
                "我需要先输出思考过程,",
                "再给出 Markdown 回答,",
                "以便前端验证折叠面板与增量渲染。",
            ]:
                yield _chunk({"reasoning_content": piece})
        answer = (
            "你好!**模拟流式回答**来了:\n\n"
            "```python\nprint('hello deepseek mock')\n```\n\n"
            "| 能力 | 状态 |\n|------|------|\n| 流式渲染 | ✅ |\n| 深度思考 | ✅ |\n"
        )
        step = 12
        for i in range(0, len(answer), step):
            yield _chunk({"content": answer[i : i + step]})
        yield "data: [DONE]\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream")


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8124, log_level="warning")
