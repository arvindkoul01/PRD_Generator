import os

os.environ.setdefault("SECRET_ENCRYPTION_KEY", "kQqQqf4qz5x8y3v0m3p9b1h6t2s7d4a1c9e6g3j0k5l=")
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.main import app


@pytest_asyncio.fixture
async def db_session():
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(bind=engine, expire_on_commit=False, class_=AsyncSession)
    async with session_maker() as session:
        yield session

    await engine.dispose()


@pytest_asyncio.fixture
async def client(db_session):
    from httpx import ASGITransport, AsyncClient

    async def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.fixture
def sample_template_payload():
    return {
        "name": "Smart Space PRD",
        "product_line": "smart_space",
        "version": "1.0",
        "sections": [
            {
                "key": "overview",
                "title": "Overview",
                "intent": "1 paragraph summary",
                "required_fields": [],
                "order": 0,
            },
            {
                "key": "problem_statement",
                "title": "Problem Statement",
                "intent": "2-3 paragraphs framing the user pain",
                "required_fields": [{"name": "impact_table", "type": "table"}],
                "order": 1,
            },
        ],
    }
