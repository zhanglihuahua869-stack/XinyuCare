from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.response import ApiException, ApiResponse, ok
from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.models.user import PatientProfile, User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenOut, UserOut, UserProfileOut

router = APIRouter(prefix="/auth", tags=["认证与用户"])


def _to_user_out(user: User, profile: PatientProfile | None) -> UserOut:
    """将 ORM 用户与档案实体转换为安全的响应模型。"""
    profile_out = (
        UserProfileOut(
            age=profile.age,
            gender=profile.gender,
            baseline_resting_hr=profile.baseline_resting_hr,
            baseline_sleep_hours=profile.baseline_sleep_hours,
            active_mock_scenario=profile.active_mock_scenario,
        )
        if profile
        else None
    )
    return UserOut(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        role=user.role,  # type: ignore[arg-type]
        profile=profile_out,
    )


@router.post("/register", response_model=ApiResponse[TokenOut])
async def register(
    payload: RegisterRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[TokenOut]:
    """注册新用户并自动初始化个人健康基线档案。"""
    exists = await db.execute(select(User).where(User.username == payload.username))
    if exists.scalar_one_or_none() is not None:
        raise ApiException("用户名已被占用", code=4090, status_code=409)

    user = User(
        username=payload.username,
        password_hash=hash_password(payload.password),
        display_name=payload.display_name,
        role="user",
    )
    db.add(user)
    await db.flush()

    profile = PatientProfile(user_id=user.id)
    db.add(profile)
    await db.commit()
    await db.refresh(user)
    await db.refresh(profile)

    token = create_access_token(user.id, user.role)
    return ok(TokenOut(access_token=token, user=_to_user_out(user, profile)), message="注册成功")


@router.post("/login", response_model=ApiResponse[TokenOut])
async def login(
    payload: LoginRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[TokenOut]:
    """校验用户名与密码并签发 JWT 访问令牌。"""
    result = await db.execute(
        select(User).where(User.username == payload.username, User.is_active.is_(True))
    )
    user = result.scalar_one_or_none()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise ApiException("用户名或密码错误", code=4013, status_code=401)

    profile_res = await db.execute(select(PatientProfile).where(PatientProfile.user_id == user.id))
    profile = profile_res.scalar_one_or_none()
    token = create_access_token(user.id, user.role)
    return ok(TokenOut(access_token=token, user=_to_user_out(user, profile)), message="登录成功")


@router.get("/me", response_model=ApiResponse[UserOut])
async def get_me(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[UserOut]:
    """获取当前已登录用户信息及其基线档案。"""
    profile_res = await db.execute(
        select(PatientProfile).where(PatientProfile.user_id == current_user.id)
    )
    profile = profile_res.scalar_one_or_none()
    return ok(_to_user_out(current_user, profile))
