"""流式对话:落库用户消息 → 组装上下文 → (可选)联网检索 → SSE 透传 DeepSeek → 落库助手消息。"""
import json
from collections.abc import AsyncIterator
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import StreamingResponse

from ..db import async_session_factory, get_session
from ..deepseek import UpstreamError, stream_chat
from ..models import ChatSession, Message, User
from ..schemas import ChatReq
from ..search import SearchError, build_search_context, web_search
from ..security import get_current_user

router = APIRouter(prefix="/api/chat", tags=["chat"])

SYSTEM_PROMPT = (
    "你是一个乐于助人的中文 AI 助手,回答准确、结构清晰。"
    "涉及代码时使用 Markdown 代码块;不确定时如实说明。"
)
CONTEXT_WINDOW = 20  # 携带最近 20 条历史消息


def _sse(obj: dict) -> str:
    """序列化为 SSE 帧:前端逐行解析 data: JSON。"""
    return f"data: {json.dumps(obj, ensure_ascii=False)}\n\n"


@router.post("/stream")
async def chat_stream(
    req: ChatReq,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
):
    session_obj = await db.get(ChatSession, req.session_id)
    if session_obj is None or session_obj.user_id != user.id:
        raise HTTPException(status_code=404, detail="会话不存在")

    # 落库用户消息
    db.add(Message(session_id=session_obj.id, role="user", content=req.content))
    if session_obj.title == "新对话":
        session_obj.title = req.content.strip()[:24] or session_obj.title
    await db.commit()

    # 组装上下文(含刚落库的本条用户消息)
    rows = await db.scalars(
        select(Message)
        .where(Message.session_id == session_obj.id)
        .order_by(Message.id.desc())
        .limit(CONTEXT_WINDOW)
    )
    history = [
        {"role": m.role, "content": m.content} for m in sorted(rows, key=lambda m: m.id)
    ]

    session_id = session_obj.id

    async def generator() -> AsyncIterator[str]:
        reasoning_buf: list[str] = []
        content_buf: list[str] = []
        try:
            messages: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]
            if req.enable_web_search:
                results = await web_search(req.content)
                messages.append(
                    {"role": "system", "content": build_search_context(req.content, results)}
                )
            messages.extend(history)

            async for reasoning, content in stream_chat(
                messages, model=req.model, enable_thinking=req.enable_thinking
            ):
                if reasoning:
                    reasoning_buf.append(reasoning)
                    yield _sse({"type": "reasoning", "delta": reasoning})
                if content:
                    content_buf.append(content)
                    yield _sse({"type": "content", "delta": content})
        except (UpstreamError, SearchError) as exc:
            yield _sse({"type": "error", "message": str(exc)})
            return
        except Exception as exc:  # noqa: BLE001
            yield _sse({"type": "error", "message": f"服务内部错误: {exc.__class__.__name__}"})
            return

        # 流正常结束:落库助手消息
        answer = "".join(content_buf)
        if answer or reasoning_buf:
            async with async_session_factory() as persist:
                persist.add(
                    Message(
                        session_id=session_id,
                        role="assistant",
                        content=answer,
                        reasoning="".join(reasoning_buf) or None,
                    )
                )
                obj = await persist.get(ChatSession, session_id)
                if obj is not None:
                    obj.updated_at = datetime.now()
                await persist.commit()
        yield _sse({"type": "done"})

    return StreamingResponse(
        generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
