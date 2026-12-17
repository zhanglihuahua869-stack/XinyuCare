import os
from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

# 在导入应用配置前设置独立测试数据库，避免污染本地运行数据
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./test_xinyucare.db")
os.environ.setdefault("AI_MOCK_MODE", "true")

from app.core.database import Base, build_engine, get_db  # noqa: E402
from app.main import create_app  # noqa: E402


@pytest.fixture
async def test_client(
    tmp_path,
) -> AsyncGenerator[tuple[AsyncClient, async_sessionmaker[AsyncSession]], None]:
    """为每个测试函数提供独立的临时数据库与 HTTP 测试客户端。"""
    db_file = tmp_path / "unit_test.db"
    test_engine = build_engine(f"sqlite+aiosqlite:///{db_file.as_posix()}")
    session_factory = async_sessionmaker(
        bind=test_engine, class_=AsyncSession, expire_on_commit=False
    )

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    app = create_app()

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = _override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client, session_factory

    await test_engine.dispose()
