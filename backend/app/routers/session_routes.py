"""会话管理:列表 / 新建 / 重命名 / 删除 / 历史消息,均限定当前用户归属。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db import get_session
from ..models import ChatSession, Message, User
from ..schemas import MessageOut, SessionCreate, SessionOut, SessionUpdate
from ..security import get_current_user

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


async def _owned_session(
    session_id: int, user: User, db: AsyncSession
) -> ChatSession:
    obj = await db.get(ChatSession, session_id)
    if obj is None or obj.user_id != user.id:
        raise HTTPException(status_code=404, detail="会话不存在")
    return obj


@router.get("", response_model=list[SessionOut])
async def list_sessions(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_session)
):
    rows = await db.scalars(
        select(ChatSession)
        .where(ChatSession.user_id == user.id)
        .order_by(ChatSession.updated_at.desc())
    )
    return [SessionOut.model_validate(s) for s in rows]


@router.post("", response_model=SessionOut)
async def create_session(
    req: SessionCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
):
    obj = ChatSession(user_id=user.id, title=req.title or "新对话")
    db.add(obj)
    await db.commit()
    await db.refresh(obj)
    return SessionOut.model_validate(obj)


@router.patch("/{session_id}", response_model=SessionOut)
async def rename_session(
    session_id: int,
    req: SessionUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
):
    obj = await _owned_session(session_id, user, db)
    obj.title = req.title
    await db.commit()
    await db.refresh(obj)
    return SessionOut.model_validate(obj)


@router.delete("/{session_id}")
async def delete_session(
    session_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
):
    obj = await _owned_session(session_id, user, db)
    await db.delete(obj)
    await db.commit()
    return {"ok": True}


@router.get("/{session_id}/messages", response_model=list[MessageOut])
async def session_messages(
    session_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
):
    obj = await _owned_session(session_id, user, db)
    rows = await db.scalars(
        select(Message).where(Message.session_id == obj.id).order_by(Message.id)
    )
    return [MessageOut.model_validate(m) for m in rows]
