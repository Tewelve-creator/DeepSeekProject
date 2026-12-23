"""Pydantic 请求/响应模型。"""
import re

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
