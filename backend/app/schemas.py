"""Pydantic 请求/响应模型。"""
import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator

USERNAME_RE = re.compile(r"^[A-Za-z0-9_\-一-龥]{3,32}$")


class RegisterReq(BaseModel):
    username: str
    password: str

    @field_validator("username")
    @classmethod
    def check_username(cls, v: str) -> str:
        if not USERNAME_RE.match(v):
            raise ValueError("用户名需为 3-32 位字母、数字、下划线、中划线或中文")
        return v

    @field_validator("password")
    @classmethod
    def check_password(cls, v: str) -> str:
        if len(v) < 6 or len(v) > 72:
            raise ValueError("密码长度需在 6-72 位之间")
        return v


LoginReq = RegisterReq


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str


class TokenOut(BaseModel):
    token: str
    user: UserOut


# ---------- 会话管理 ----------
class SessionCreate(BaseModel):
    title: str | None = None

    @field_validator("title")
    @classmethod
    def check_title(cls, v: str | None) -> str | None:
        if v is not None and (len(v.strip()) == 0 or len(v) > 100):
            raise ValueError("会话标题需为 1-100 个字符")
        return v.strip() if v else v


class SessionUpdate(BaseModel):
    title: str

    @field_validator("title")
    @classmethod
    def check_title(cls, v: str) -> str:
        if len(v.strip()) == 0 or len(v) > 100:
            raise ValueError("会话标题需为 1-100 个字符")
        return v.strip()


class SessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    created_at: datetime
    updated_at: datetime


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str
    content: str
    reasoning: str | None = None
    created_at: datetime


# ---------- 流式对话 ----------
ModelName = Literal["deepseek-chat", "deepseek-reasoner"]


class ChatReq(BaseModel):
    session_id: int
    content: str
    model: ModelName = "deepseek-chat"
    enable_thinking: bool = True
    enable_web_search: bool = False

    @field_validator("content")
    @classmethod
    def check_content(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("消息内容不能为空")
        if len(v) > 8000:
            raise ValueError("消息过长(上限 8000 字符)")
        return v
