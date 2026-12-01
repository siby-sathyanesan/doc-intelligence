from collections.abc import AsyncIterator
from typing import Annotated

from sqlalchemy.ext.asyncio import AsyncSession
from taskiq import TaskiqDepends, TaskiqState

TaskState = Annotated[TaskiqState, TaskiqDepends()]


async def get_db_session(state: TaskState) -> AsyncIterator[AsyncSession]:
    """Session for a task. This dependency commits; request sessions do not."""
    async with state.db_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
