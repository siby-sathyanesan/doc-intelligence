import logging

import httpx
from botocore.exceptions import ClientError  # type: ignore[import-untyped]
from pypdf.errors import PyPdfError
from sqlalchemy.ext.asyncio import AsyncSession

import app.db.models_registry  # noqa: F401
from app.core.cache import cache_delete, document_cache_key
from app.modules.documents.classify import summarise
from app.modules.documents.extract import extract_text
from app.modules.documents.models.document import DocumentStatus
from app.modules.documents.repository import DocumentRepository
from app.modules.documents.storage import read_file
from app.modules.organisations.repository import TagRepository

logger = logging.getLogger(__name__)


async def run_processing(session: AsyncSession, document_uuid: str) -> dict[str, str]:
    """Task body. Commits the processing status before the model call."""
    documents = DocumentRepository(session)
    document = await documents.claim_pending(document_uuid)
    if document is None:
        return {"status": "skipped"}
    await session.commit()

    try:
        data = await read_file(document.storage_key)
        text, page_count = extract_text(document.filename, data)
        if not text:
            raise ValueError("No text could be extracted")
        tags = await TagRepository(session).list_for_organisation(
            document.organisation_id
        )
        allowed = {tag.slug: tag for tag in tags}
        summary, slugs = await summarise(text, set(allowed))
        document.summary = summary
        document.extracted_metadata = {
            "char_count": len(text),
            "page_count": page_count,
        }
        document.error_message = None
        document.status = DocumentStatus.COMPLETED
        await documents.replace_tags(
            document.id,
            [allowed[slug].id for slug in slugs],
        )
        await session.commit()
    except (httpx.HTTPError, ClientError):
        document.status = DocumentStatus.PENDING
        await session.commit()
        raise
    except (ValueError, TypeError, OSError, PyPdfError) as exc:
        document.status = DocumentStatus.FAILED
        document.error_message = str(exc)[:500]
        await session.commit()
        await _drop_cache(document_uuid)
        return {"status": "failed"}
    await _drop_cache(document_uuid)
    logger.info("processed document %s", document_uuid)
    return {"status": "completed"}


async def _drop_cache(document_uuid: str) -> None:
    try:
        await cache_delete(document_cache_key(document_uuid))
    except Exception:
        logger.warning(
            "document cache delete failed for %s", document_uuid, exc_info=True
        )
