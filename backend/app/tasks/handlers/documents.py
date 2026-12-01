import logging

import httpx
from botocore.exceptions import ClientError  # type: ignore[import-untyped]
from sqlalchemy.ext.asyncio import AsyncSession
from taskiq import TaskiqDepends

from app.modules.documents.processing import run_processing
from app.tasks.broker import broker
from app.tasks.dependencies import get_db_session
from app.tasks.exceptions import RetryableError

logger = logging.getLogger(__name__)

DEFAULT_TASK_TIMEOUT = 300
DEFAULT_MAX_RETRIES = 3
_DB = TaskiqDepends(get_db_session)


@broker.task(
    task_name="documents.process",
    timeout=DEFAULT_TASK_TIMEOUT,
    max_retries=DEFAULT_MAX_RETRIES,
    retry_on_error=True,
)
async def process_document(
    document_uuid: str,
    idempotency_key: str,
    db: AsyncSession = _DB,  # type: ignore[assignment]
) -> dict[str, str]:
    logger.info("documents.process %s key %s", document_uuid, idempotency_key)
    try:
        return await run_processing(db, document_uuid)
    except (httpx.HTTPError, ClientError) as exc:
        raise RetryableError(exc.__class__.__name__) from exc
