import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from app.core.config import get_settings
from app.core.database import AsyncSessionLocal, Base, engine
from app.core.response import ApiException, api_exception_handler, validation_exception_handler
from app.core.security import hash_password
from app.models import PatientProfile, User
from app.routers import assessments, auth, healing, knowledge, system, wearables
from app.services.wearable_simulator import ensure_mock_session_history

logger = logging.getLogger(__name__)


async def _seed_demo_user() -> None:
    """开发环境下自动初始化演示体验账号（demo / 123456），便于开箱体验。"""
    async with AsyncSessionLocal() as db:
        exists = await db.execute(select(User).where(User.username == "demo"))
        if exists.scalar_one_or_none() is not None:
            return
        demo_user = User(
            username="demo",
            password_hash=hash_password("123456"),
            display_name="体验用户",
            role="user",
        )
        db.add(demo_user)
        await db.flush()
        db.add(PatientProfile(user_id=demo_user.id, age=28, gender="未知"))
        await db.commit()
        await ensure_mock_session_history(db=db, user_id=demo_user.id, scenario="normal", days=30)
        logger.info("已初始化默认演示账号 demo")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """应用启动与退出生命周期管理。"""
    settings = get_settings()
    # 开发环境自动建表（生产环境统一由 Alembic 迁移管理）
    if settings.APP_ENV == "development":
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        await _seed_demo_user()
    yield
    await engine.dispose()


def create_app() -> FastAPI:
    """构建并返回配置完备的 FastAPI 实例。"""
    settings = get_settings()
    app = FastAPI(
        title=f"{settings.APP_NAME} API",
        version="0.1.0",
        docs_url="/docs" if settings.DEBUG else None,
        redoc_url="/redoc" if settings.DEBUG else None,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.add_exception_handler(ApiException, api_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(RequestValidationError, validation_exception_handler)  # type: ignore[arg-type]

    app.include_router(system.router, prefix=settings.API_PREFIX)
    app.include_router(auth.router, prefix=settings.API_PREFIX)
    app.include_router(wearables.router, prefix=settings.API_PREFIX)
    app.include_router(assessments.router, prefix=settings.API_PREFIX)
    app.include_router(healing.router, prefix=settings.API_PREFIX)
    app.include_router(knowledge.router, prefix=settings.API_PREFIX)
    return app


app = create_app()
