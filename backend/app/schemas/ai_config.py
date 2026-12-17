from typing import Literal

from pydantic import BaseModel


class AISlotStatus(BaseModel):
    """单个 AI 能力槽位状态（仅展示脱敏后配置信息）。"""

    slot: Literal["chat", "vision", "asr", "embedding"]
    base_url: str
    model: str
    is_configured: bool
    api_key_masked: str


class AIStatusOut(BaseModel):
    """系统 AI 网关总览状态。"""

    mock_mode: bool
    timeout_seconds: int
    slots: list[AISlotStatus]
