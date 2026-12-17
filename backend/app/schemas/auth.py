from typing import Literal

from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    """用户注册入参。"""

    username: str = Field(..., min_length=3, max_length=32, pattern=r"^[a-zA-Z0-9_]+$")
    password: str = Field(..., min_length=6, max_length=64)
    display_name: str = Field(..., min_length=1, max_length=32)


class LoginRequest(BaseModel):
    """用户登录入参。"""

    username: str = Field(..., min_length=3, max_length=32)
    password: str = Field(..., min_length=6, max_length=64)


class UserProfileOut(BaseModel):
    """用户健康基线档案输出。"""

    age: int | None = None
    gender: str | None = None
    baseline_resting_hr: int
    baseline_sleep_hours: float
    active_mock_scenario: str


class UserOut(BaseModel):
    """登录用户信息输出（不含敏感密码字段）。"""

    id: int
    username: str
    display_name: str
    role: Literal["user", "doctor", "admin"]
    profile: UserProfileOut | None = None


class TokenOut(BaseModel):
    """登录成功返回的 Token 与用户信息。"""

    access_token: str
    token_type: str = "bearer"
    user: UserOut
