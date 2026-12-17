from collections.abc import AsyncGenerator

from sqlalchemy import event
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings


class Base(DeclarativeBase):
    """SQLAlchemy ORM 统一基类。"""


def build_engine(database_url: str) -> AsyncEngine:
    """
    根据数据库连接串构造异步引擎，同时兼容 PostgreSQL 与本地 SQLite 调试模式。
    :param database_url: SQLAlchemy 异步连接字符串
    :return: 配置完成的 AsyncEngine 实例
    """
    is_sqlite = database_url.startswith("sqlite")
    connect_args = {"check_same_thread": False} if is_sqlite else {}
    engine = create_async_engine(
        database_url,
        echo=False,
        future=True,
        pool_pre_ping=not is_sqlite,
        connect_args=connect_args,
    )
    if is_sqlite:
        # 本地 SQLite 兼容模式下开启外键约束以保持与 PostgreSQL 一致的行为
        @event.listens_for(engine.sync_engine, "connect")
        def _enable_sqlite_fk(dbapi_conn, _connection_record) -> None:
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


settings = get_settings()
engine: AsyncEngine = build_engine(settings.DATABASE_URL)
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI 依赖注入：提供请求级异步数据库会话。"""
    async with AsyncSessionLocal() as session:
        yield session
