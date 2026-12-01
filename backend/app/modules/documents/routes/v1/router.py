from fastapi import APIRouter, UploadFile

from app.api.errors import http_error
from app.core.exceptions import AppError
from app.core.pagination import Pagination, paginated_payload
from app.modules.documents.schema import DocumentResponse
from app.modules.documents.services import DocumentService
from app.modules.users.dependencies import CurrentUser, DbSession

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("", status_code=202, response_model=DocumentResponse)
async def upload_document(
    file: UploadFile,
    user: CurrentUser,
    db: DbSession,
) -> DocumentResponse:
    data = await file.read()
    try:
        return await DocumentService(db).upload(
            user,
            file.filename or "",
            file.content_type or "",
            data,
        )
    except AppError as exc:
        raise http_error(exc) from exc


@router.get("")
async def list_documents(
    pagination: Pagination,
    user: CurrentUser,
    db: DbSession,
) -> dict[str, object]:
    try:
        result = await DocumentService(db).list_documents(
            user,
            pagination.page,
            pagination.per_page,
        )
    except AppError as exc:
        raise http_error(exc) from exc
    return paginated_payload(result)


@router.get("/{document_uuid}", response_model=DocumentResponse)
async def get_document(
    document_uuid: str,
    user: CurrentUser,
    db: DbSession,
) -> DocumentResponse:
    try:
        return await DocumentService(db).get_document(user, document_uuid)
    except AppError as exc:
        raise http_error(exc) from exc


@router.post("/{document_uuid}/reprocess", response_model=DocumentResponse)
async def reprocess_document(
    document_uuid: str,
    user: CurrentUser,
    db: DbSession,
) -> DocumentResponse:
    try:
        return await DocumentService(db).reprocess(user, document_uuid)
    except AppError as exc:
        raise http_error(exc) from exc
