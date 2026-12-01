import asyncio
from datetime import UTC, datetime
from logging.config import fileConfig

from alembic.operations.ops import MigrationScript
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

import app.db.models_registry  # noqa: F401
from alembic import context
from app.core.config import settings
from app.db.base import Base

config = context.config

# ConfigParser treats `%` as interpolation. Escape so passwords survive.
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL.replace("%", "%%"))

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def process_revision_directives(
    _context: object,
    _revision: tuple[str, ...] | None,
    directives: list[MigrationScript],
) -> None:
    """Stamp new revisions with a UTC timestamp so the id matches the filename prefix."""
    if not directives:
        return
    directives[0].rev_id = datetime.now(UTC).strftime("%Y%m%d%H%M%S")


def run_migrations_offline() -> None:
    """Run migrations without a live DBAPI connection."""
    context.configure(
        url=settings.DATABASE_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        process_revision_directives=process_revision_directives,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        process_revision_directives=process_revision_directives,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Run migrations against the configured async engine."""
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
