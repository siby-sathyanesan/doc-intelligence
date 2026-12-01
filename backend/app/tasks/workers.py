from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from taskiq import TaskiqEvents, TaskiqState

import app.db.models_registry  # noqa: F401
from app.core.config import settings
from app.tasks.broker import broker


@broker.on_event(TaskiqEvents.WORKER_STARTUP)
async def startup(state: TaskiqState) -> None:
    engine = create_async_engine(
        settings.DATABASE_URL,
        pool_size=5,
        max_overflow=10,
        pool_recycle=3600,
    )
    state.engine = engine
    state.db_session_factory = async_sessionmaker(engine, expire_on_commit=False)


@broker.on_event(TaskiqEvents.WORKER_SHUTDOWN)
async def shutdown(state: TaskiqState) -> None:
    engine = getattr(state, "engine", None)
    if engine is not None:
        await engine.dispose()
