from fastapi import APIRouter

from app.api.errors import http_error
from app.core.exceptions import AppError
from app.core.pagination import Pagination, paginated_payload
from app.modules.documents.schema import (
    DocumentCompleteRequest,
    DocumentConstraintsResponse,
    DocumentPresignRequest,
    DocumentPresignResponse,
    DocumentResponse,
)
from app.modules.documents.services import DocumentService
from app.modules.users.dependencies import CurrentUser, DbSession

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("/constraints", response_model=DocumentConstraintsResponse)
async def document_constraints(
    _user: CurrentUser,
    db: DbSession,
) -> DocumentConstraintsResponse:
    return DocumentService(db).constraints()


@router.post("/presign", response_model=DocumentPresignResponse)
async def presign_document(
    body: DocumentPresignRequest,
    user: CurrentUser,
    db: DbSession,
) -> DocumentPresignResponse:
    try:
        return await DocumentService(db).presign(user, body)
    except AppError as exc:
        raise http_error(exc) from exc


@router.post("/complete", status_code=202, response_model=DocumentResponse)
async def complete_document(
    body: DocumentCompleteRequest,
    user: CurrentUser,
    db: DbSession,
) -> DocumentResponse:
    try:
        return await DocumentService(db).complete(user, body)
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