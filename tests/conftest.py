import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.database import Base, get_db
from app.dependencies import get_redis, get_ai_client
from app.main import app
from app.services.ai_client import AIClient
import fakeredis.aioredis

# БД: SQLite in-memory для тестов


@pytest.fixture
async def test_db():
    """Тестовая БД в оперативной памяти (быстро, изолированно)."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    TestSessionLocal = async_sessionmaker(engine, expire_on_commit=False)

    async def override_get_db():
        async with TestSessionLocal() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    yield

    await engine.dispose()
    app.dependency_overrides.clear()


# Redis: fakeredis
@pytest.fixture
async def test_redis():
    """Фейковый Redis для тестов."""
    client = fakeredis.aioredis.FakeRedis(decode_responses=True)

    async def override_get_redis():
        yield client

    app.dependency_overrides[get_redis] = override_get_redis

    yield client

    await client.aclose()
    app.dependency_overrides.pop(get_redis, None)


# HTTP-клиент
@pytest.fixture
async def client(test_db, test_redis):
    """AsyncClient для тестирования API."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

