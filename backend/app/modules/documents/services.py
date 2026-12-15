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
from app.modules.documents.policy import allowed_extensions
from app.modules.documents.repository import DocumentRepository
from app.modules.documents.schema import (
    DocumentCompleteRequest,
    DocumentConstraintsResponse,
    DocumentPresignRequest,
    DocumentPresignResponse,
    DocumentResponse,
    document_response,
)
from app.modules.documents.storage import head_object, presign_put
from app.modules.organisations.repository import (
    OrganisationMemberRepository,
    OrganisationRepository,
)
from app.modules.users.models.user import User
from app.tasks.handlers.documents import process_document

_MEMBERSHIP_READERS: set[str] = {"member", "viewer"}
_MEMBERSHIP_WRITERS: set[str] = {"member"}

class DocumentService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.documents = DocumentRepository(session)
        self.memberships = OrganisationMemberRepository(session)
        self.organisations = OrganisationRepository(session)

    def constraints(self) -> DocumentConstraintsResponse:
        return DocumentConstraintsResponse(
            max_upload_bytes=settings.MAX_UPLOAD_BYTES,
            allowed_extensions=sorted(allowed_extensions()),
        )

    async def presign(
        self,
        user: User,
        body: DocumentPresignRequest,
    ) -> DocumentPresignResponse:
        organisation = await self._upload_organisation(user)
        self._validate_upload_fields(body.name, body.filename, body.size_bytes)
        document_uuid = str(uuid4())
        safe_name = self._filename(body.filename)
        storage_key = self._storage_key(
            organisation.uuid,
            document_uuid,
            safe_name,
        )
        content_type = body.content_type or "application/octet-stream"
        try:
            upload_url = await presign_put(storage_key, content_type)
        except Exception as exc:
            # region agent log
            import json
            import time
            from pathlib import Path

            log_path = (
                Path(__file__).resolve().parents[2] / ".cursor" / "debug-e2259e.log"
            )
            payload = {
                "sessionId": "e2259e",
                "hypothesisId": "A",
                "location": "services.py:presign",
                "message": "presign failed",
                "data": {"error_type": type(exc).__name__, "error": str(exc)[:300]},
                "timestamp": int(time.time() * 1000),
            }
            try:
                log_path.parent.mkdir(parents=True, exist_ok=True)
                with log_path.open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(payload) + "\n")
            except OSError:
                pass
            # endregion
            raise
        return DocumentPresignResponse(
            document_uuid=document_uuid,
            upload_url=upload_url,
            headers={"Content-Type": content_type},
        )

    async def complete(
        self,
        user: User,
        body: DocumentCompleteRequest,
    ) -> DocumentResponse:
        organisation = await self._upload_organisation(user)
        self._validate_upload_fields(body.name, body.filename, body.size_bytes)
        safe_name = self._filename(body.filename)
        storage_key = self._storage_key(
            organisation.uuid,
            body.document_uuid,
            safe_name,
        )
        try:
            meta = await head_object(storage_key)
        except Exception as exc:
            raise BadRequestError(
                "Uploaded file not found. Complete the upload before confirming."
            ) from exc
        actual_size = int(meta.get("ContentLength", 0))
        if actual_size != body.size_bytes:
            raise BadRequestError("Uploaded file size does not match declaration")
        if actual_size > settings.MAX_UPLOAD_BYTES:
            raise BadRequestError("File is too large")
        existing = await self.documents.get_by_uuid(body.document_uuid)
        if existing is not None:
            raise ConflictError("Document already registered")
        content_type = body.content_type or meta.get(
            "ContentType",
            "application/octet-stream",
        )
        document = await self.documents.create(
            document_uuid=body.document_uuid,
            organisation_id=organisation.id,
            uploaded_by_id=user.id,
            name=body.name.strip(),
            filename=safe_name,
            content_type=str(content_type),
            storage_key=storage_key,
            size_bytes=actual_size,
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
        organisation_ids = await self._readable_organisation_ids(user)
        if not organisation_ids:
            raise ForbiddenError("You are not in an organisation")
        skip = (page - 1) * per_page
        rows = await self.documents.list_for_organisations(
            organisation_ids, skip, per_page
        )
        total = await self.documents.count_for_organisations(organisation_ids)
        tags = await self.documents.tags_for_documents([row.id for row in rows])
        items = [document_response(row, tags.get(row.id, [])) for row in rows]
        return PaginatedResult(items=items, total=total, page=page, per_page=per_page)

    async def get_document(self, user: User, document_uuid: str) -> DocumentResponse:
        readable = await self._readable_organisation_ids(user)
        if not readable:
            raise ForbiddenError("You are not in an organisation")
        document = await self._owned(user, document_uuid, readable)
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
        writable = await self._writable_organisation_ids(user)
        if not writable:
            raise ForbiddenError("Only members can process documents")
        document = await self._owned(user, document_uuid, writable)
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

    @staticmethod
    def _storage_key(
        organisation_uuid: str,
        document_uuid: str,
        filename: str,
    ) -> str:
        return f"document/organisations/{organisation_uuid}/{document_uuid}/{filename}"

    async def _upload_organisation(self, user: User):
        organisation_id = await self._upload_organisation_id(user)
        organisation = await self.organisations.get_by_id(organisation_id)
        if organisation is None:
            raise BadRequestError("Organisation not found")
        return organisation

    async def _owned(
        self,
        user: User,
        document_uuid: str,
        allowed_organisation_ids: list[int],
    ) -> Document:
        document = await self.documents.get_by_uuid(document_uuid)
        if document is None or document.organisation_id not in allowed_organisation_ids:
            raise NotFoundError("Document not found")
        return document

    async def _readable_organisation_ids(self, user: User) -> list[int]:
        organisation_id = await self._default_organisation_id(user, _MEMBERSHIP_READERS)
        return [organisation_id] if organisation_id is not None else []

    async def _writable_organisation_ids(self, user: User) -> list[int]:
        organisation_id = await self._default_organisation_id(user, _MEMBERSHIP_WRITERS)
        return [organisation_id] if organisation_id is not None else []

    async def _upload_organisation_id(self, user: User) -> int:
        organisation_id = await self._default_organisation_id(user, _MEMBERSHIP_WRITERS)
        if organisation_id is not None:
            return organisation_id
        if user.default_organisation_id is None:
            writable = await self.memberships.list_organisation_ids_for_user(
                user.id,
                roles=_MEMBERSHIP_WRITERS,
            )
            if not writable:
                raise ForbiddenError("Only members can upload documents")
            raise BadRequestError("Choose an organisation before uploading")
        raise ForbiddenError("Only members can upload documents")

    async def _default_organisation_id(
        self,
        user: User,
        allowed_roles: set[str],
    ) -> int | None:
        if user.default_organisation_id is None:
            return None
        membership = await self.memberships.get_membership(
            user.id,
            user.default_organisation_id,
        )
        if membership is None or membership.role not in allowed_roles:
            return None
        return user.default_organisation_id

    def _validate_upload_fields(
        self,
        name: str,
        filename: str,
        size_bytes: int,
    ) -> None:
        if not name.strip():
            raise BadRequestError("Document name is required")
        if size_bytes > settings.MAX_UPLOAD_BYTES:
            raise BadRequestError("File is too large")
        self._filename(filename)

    def _filename(self, filename: str) -> str:
        safe_name = Path(filename or "").name
        if safe_name in {"", ".", ".."} or len(safe_name) > 255:
            raise BadRequestError("File name is required")
        suffix = Path(safe_name).suffix.lower()
        allowed = allowed_extensions()
        if suffix not in allowed:
            allowed_list = ", ".join(sorted(allowed))
            raise BadRequestError(
                f"File type not allowed. Supported extensions: {allowed_list}"
            )
        return safe_name