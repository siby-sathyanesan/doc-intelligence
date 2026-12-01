from pathlib import Path
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import (
    DOCUMENT_CACHE_TTL,
    cache_delete,
    cache_get,
    cache_set,
    document_cache_key,
)
from app.core.config import settings
from app.core.exceptions import (
    BadRequestError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.core.pagination import PaginatedResult
from app.modules.documents.models.document import Document, DocumentStatus
from app.modules.documents.repository import DocumentRepository
from app.modules.documents.schema import DocumentResponse, document_response
from app.modules.documents.storage import store_file
from app.modules.users.models.user import Role, User
from app.tasks.handlers.documents import process_document

_ALLOWED_SUFFIXES = {".txt", ".md", ".pdf"}
_WRITERS: set[str] = {Role.MEMBER, Role.ADMIN}
_READERS: set[str] = {Role.MEMBER, Role.VIEWER, Role.ADMIN}


class DocumentService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.documents = DocumentRepository(session)

    async def upload(
        self,
        user: User,
        filename: str,
        content_type: str,
        data: bytes,
    ) -> DocumentResponse:
        organisation_id = self._organisation_id(
            user, _WRITERS, "Only members can process documents"
        )
        safe_name = self._filename(filename)
        if not data:
            raise BadRequestError("File is empty")
        if len(data) > settings.MAX_UPLOAD_BYTES:
            raise BadRequestError("File is too large")
        document_uuid = str(uuid4())
        storage_key = f"{organisation_id}/{document_uuid}/{safe_name}"
        await store_file(storage_key, data, content_type or "application/octet-stream")
        document = await self.documents.create(
            document_uuid=document_uuid,
            organisation_id=organisation_id,
            uploaded_by_id=user.id,
            filename=safe_name,
            content_type=content_type or "application/octet-stream",
            storage_key=storage_key,
            size_bytes=len(data),
        )
        await process_document.kiq(
            document_uuid=document.uuid,
            idempotency_key=document.uuid,
        )
        return document_response(document, [])

    async def list_documents(
        self,
        user: User,
        page: int,
        per_page: int,
    ) -> PaginatedResult[DocumentResponse]:
        organisation_id = self._organisation_id(
            user, _READERS, "You are not in an organisation"
        )
        skip = (page - 1) * per_page
        rows = await self.documents.list_for_organisation(
            organisation_id, skip, per_page
        )
        total = await self.documents.count_for_organisation(organisation_id)
        tags = await self.documents.tags_for_documents([row.id for row in rows])
        items = [document_response(row, tags.get(row.id, [])) for row in rows]
        return PaginatedResult(items=items, total=total, page=page, per_page=per_page)

    async def get_document(self, user: User, document_uuid: str) -> DocumentResponse:
        self._organisation_id(user, _READERS, "You are not in an organisation")
        document = await self._owned(user, document_uuid)
        cached = await cache_get(document_cache_key(document.uuid))
        if isinstance(cached, dict) and cached.get("status") == document.status:
            return DocumentResponse.model_validate(cached)
        tags = await self.documents.tags_for_documents([document.id])
        response = document_response(document, tags.get(document.id, []))
        await cache_set(
            document_cache_key(document.uuid),
            response.model_dump(mode="json"),
            DOCUMENT_CACHE_TTL,
        )
        return response

    async def reprocess(self, user: User, document_uuid: str) -> DocumentResponse:
        self._organisation_id(user, _WRITERS, "Only members can process documents")
        document = await self._owned(user, document_uuid)
        if document.status == DocumentStatus.PENDING:
            raise ConflictError("Document is already queued")
        document.status = DocumentStatus.PENDING
        document.summary = None
        document.error_message = None
        document.extracted_metadata = None
        await self.documents.replace_tags(document.id, [])
        await self.session.flush()
        await cache_delete(document_cache_key(document.uuid))
        await process_document.kiq(
            document_uuid=document.uuid,
            idempotency_key=document.uuid,
        )
        return document_response(document, [])

    async def _owned(self, user: User, document_uuid: str) -> Document:
        document = await self.documents.get_by_uuid(document_uuid)
        if document is None or document.organisation_id != user.organisation_id:
            raise NotFoundError("Document not found")
        return document

    def _organisation_id(self, user: User, roles: set[str], message: str) -> int:
        if user.organisation_id is None or user.role not in roles:
            raise ForbiddenError(message)
        return user.organisation_id

    def _filename(self, filename: str) -> str:
        safe_name = Path(filename or "").name
        if safe_name in {"", ".", ".."} or len(safe_name) > 255:
            raise BadRequestError("File name is required")
        if Path(safe_name).suffix.lower() not in _ALLOWED_SUFFIXES:
            raise BadRequestError("Only .txt, .md, and .pdf files are supported")
        return safe_name
