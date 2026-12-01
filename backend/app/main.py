from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import taskiq_fastapi
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.health import router as health_router
from app.api.v1.router import router as v1_router
from app.core.config import settings
from app.core.logging import get_logger, setup_logging
from app.core.response_wrapper import ResponseWrapperMiddleware
from app.db.seeders.admin import seed_admin
from app.db.session import async_session_maker, engine
from app.tasks.broker import broker

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    setup_logging()
    logger.info("Starting doc-intelligence")
    async with async_session_maker() as session:
        await seed_admin(session)
        await session.commit()
    if not broker.is_worker_process:
        await broker.startup()
    yield
    if not broker.is_worker_process:
        await broker.shutdown()
    await engine.dispose()
    logger.info("Database engine disposed")


def create_app() -> FastAPI:
    application = FastAPI(title="doc-intelligence", lifespan=lifespan)
    application.add_middleware(ResponseWrapperMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.CORS_ORIGINS],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.include_router(health_router)
    application.include_router(v1_router)
    return application


app = create_app()
taskiq_fastapi.init(broker, "app.main:app")
