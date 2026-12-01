"""Run seeders in dependency order and commit once."""

import asyncio
import logging

from app.db.seeders.admin import seed_admin
from app.db.session import AsyncSessionLocal

logger = logging.getLogger(__name__)


async def init_db() -> None:
    async with AsyncSessionLocal() as session:
        await seed_admin(session)
        await session.commit()
    logger.info("Database seeders completed successfully")


if __name__ == "__main__":
    asyncio.run(init_db())
