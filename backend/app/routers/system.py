from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.config import get_settings
from app.core.response import ApiResponse, ok
from app.core.security import get_current_user, mask_secret
from app.models.user import User
from app.schemas.ai_config import AISlotStatus, AIStatusOut

router = APIRouter(prefix="/system", tags=["系统监控与AI配置"])


@router.get("/health", response_model=ApiResponse[dict[str, str]])
async def health_check() -> ApiResponse[dict[str, str]]:
    """基础服务健康探针。"""
    settings = get_settings()
    return ok({"app": settings.APP_NAME, "env": settings.APP_ENV, "status": "healthy"})


@router.get("/ai-status", response_model=ApiResponse[AIStatusOut])
async def get_ai_status(
    _current_user: Annotated[User, Depends(get_current_user)],
) -> ApiResponse[AIStatusOut]:
    """查看 4 个 AI 槽位配置状态（API Key 仅返回脱敏摘要）。"""
    settings = get_settings()
    slots = [
        AISlotStatus(
            slot=name,  # type: ignore[arg-type]
            base_url=cfg.base_url,
            model=cfg.model,
            is_configured=cfg.is_configured,
            api_key_masked=mask_secret(cfg.api_key),
        )
        for name, cfg in settings.get_ai_slots().items()
    ]
    return ok(
        AIStatusOut(
            mock_mode=settings.AI_MOCK_MODE,
            timeout_seconds=settings.AI_REQUEST_TIMEOUT_SECONDS,
            slots=slots,
        )
    )
