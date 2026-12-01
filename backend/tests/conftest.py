import logging
from collections.abc import AsyncIterator
from unittest.mock import AsyncMock

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from hypothesis import settings as hypothesis_settings
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

import app.db.models_registry  # side-effect import: registers ORM models
from app.core.config import settings
from app.db.base import Base
from app.db.session import get_db
from app.main import app

TEST_DATABASE_NAME = "doc_intelligence_test_db"
DATABASE_URL = (
    make_url(settings.DATABASE_URL)
    .set(database=TEST_DATABASE_NAME)
    .render_as_string(hide_password=False)
)

hypothesis_settings.register_profile(
    "default",
    max_examples=50,
    deadline=None,
)
hypothesis_settings.load_profile("default")


@pytest_asyncio.fixture(scope="session")
async def test_db_engine() -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(DATABASE_URL, poolclass=NullPool)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture(scope="session", autouse=True)
async def cleanup_connections() -> AsyncIterator[None]:
    yield
    try:
        from app.db.session import engine

        await engine.dispose()
    except Exception:
        logging.getLogger(__name__).debug(
            "Could not dispose the application engine",
            exc_info=True,
        )


@pytest_asyncio.fixture
async def db_session(
    test_db_engine: AsyncEngine,
    request: pytest.FixtureRequest,
) -> AsyncIterator[AsyncSession]:
    if request.node.get_closest_marker("database_isolation"):
        maker = async_sessionmaker(
            test_db_engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )
        async with maker() as session:
            yield session
        return
    async with test_db_engine.connect() as conn:
        await conn.begin()
        await conn.begin_nested()
        session = AsyncSession(bind=conn, expire_on_commit=False)
        yield session
        await session.close()
        await conn.rollback()


@pytest.fixture
def mock_db_session() -> AsyncMock:
    session = AsyncMock(spec=AsyncSession)
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.flush = AsyncMock()
    session.refresh = AsyncMock()
    return session


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncIterator[AsyncClient]:
    db_session.expire_on_commit = False

    async def override_get_db() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as http_client:
            yield http_client
    finally:
        app.dependency_overrides.clear()
