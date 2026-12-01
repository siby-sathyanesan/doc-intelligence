"""Bootstrap platform admin. Idempotent: matched by email, inserted only when missing."""

import asyncio
import logging
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

import app.db.models_registry  # noqa: F401
from app.core.config import settings
from app.core.security import hash_password
from app.db.session import AsyncSessionLocal
from app.modules.users.models.user import Role
from app.modules.users.repository import UserRepository

logger = logging.getLogger(__name__)


async def seed_admin(session: AsyncSession) -> None:
    email = settings.BOOTSTRAP_ADMIN_EMAIL.strip().lower()
    if not email or not settings.BOOTSTRAP_ADMIN_PASSWORD:
        logger.warning("Bootstrap admin is not configured")
        return
    repository = UserRepository(session)
    if await repository.get_by_email(email) is not None:
        return
    user = await repository.create(
        email=email,
        password_hash=hash_password(settings.BOOTSTRAP_ADMIN_PASSWORD),
        full_name="Administrator",
        role=Role.ADMIN,
    )
    user.email_verified_at = datetime.now(UTC)
    await session.flush()
    logger.info("Created bootstrap admin %s", email)


async def run_admin_seeder() -> None:
    try:
        async with AsyncSessionLocal() as session:
            await seed_admin(session)
            await session.commit()
    except Exception:
        logger.exception("Error running admin seeder")
        raise


if __name__ == "__main__":
    asyncio.run(run_admin_seeder())
