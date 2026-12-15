from typing import Annotated

from fastapi import APIRouter, Query

from app.api.errors import http_error
from app.core.exceptions import AppError
from app.core.pagination import Pagination, paginated_payload
from app.modules.organisations.schema import (
    ApproveJoinRequest,
    JoinRequestResponse,
    MyOrganisationJoinStatus,
    OrganisationCreate,
    OrganisationResponse,
    OrganisationUpdate,
    TagCreate,
    TagResponse,
    TagUpdate,
)
from app.modules.organisations.services import OrganisationService
from app.modules.users.dependencies import AdminUser, CurrentUser, DbSession

StatusFilter = Annotated[str | None, Query()]

organisations_router = APIRouter(prefix="/organisations", tags=["organisations"])
join_requests_router = APIRouter(prefix="/join-requests", tags=["join-requests"])
tags_router = APIRouter(prefix="/tags", tags=["tags"])


@organisations_router.post("", status_code=201, response_model=OrganisationResponse)
async def create_organisation(
    body: OrganisationCreate,
    _: AdminUser,
    db: DbSession,
) -> OrganisationResponse:
    try:
        return await OrganisationService(db).create_organisation(body.name)
    except AppError as exc:
        raise http_error(exc) from exc


@organisations_router.get("")
async def list_organisations(
    pagination: Pagination,
    _: CurrentUser,
    db: DbSession,
) -> dict[str, object]:
    try:
        result = await OrganisationService(db).list_organisations(
            pagination.page,
            pagination.per_page,
        )
    except AppError as exc:
        raise http_error(exc) from exc
    return paginated_payload(result)


@organisations_router.get("/{organisation_uuid}", response_model=OrganisationResponse)
async def get_organisation(
    organisation_uuid: str,
    _: CurrentUser,
    db: DbSession,
) -> OrganisationResponse:
    try:
        return await OrganisationService(db).get_organisation(organisation_uuid)
    except AppError as exc:
        raise http_error(exc) from exc


@organisations_router.patch("/{organisation_uuid}", response_model=OrganisationResponse)
async def update_organisation(
    organisation_uuid: str,
    body: OrganisationUpdate,
    _: AdminUser,
    db: DbSession,
) -> OrganisationResponse:
    try:
        return await OrganisationService(db).update_organisation(
            organisation_uuid, body.name
        )
    except AppError as exc:
        raise http_error(exc) from exc


@organisations_router.delete("/{organisation_uuid}")
async def delete_organisation(
    organisation_uuid: str,
    _: AdminUser,
    db: DbSession,
) -> dict[str, bool]:
    try:
        return await OrganisationService(db).delete_organisation(organisation_uuid)
    except AppError as exc:
        raise http_error(exc) from exc


@organisations_router.get(
    "/{organisation_uuid}/join-requests/me",
    response_model=MyOrganisationJoinStatus,
)
async def my_join_status(
    organisation_uuid: str,
    user: CurrentUser,
    db: DbSession,
) -> MyOrganisationJoinStatus:
    try:
        return await OrganisationService(db).my_join_status(user, organisation_uuid)
    except AppError as exc:
        raise http_error(exc) from exc


@organisations_router.post(
    "/{organisation_uuid}/join-requests",
    status_code=201,
    response_model=JoinRequestResponse,
)
async def request_join(
    organisation_uuid: str,
    user: CurrentUser,
    db: DbSession,
) -> JoinRequestResponse:
    try:
        return await OrganisationService(db).request_join(user, organisation_uuid)
    except AppError as exc:
        raise http_error(exc) from exc


@organisations_router.post(
    "/{organisation_uuid}/tags",
    status_code=201,
    response_model=TagResponse,
)
async def create_tag(
    organisation_uuid: str,
    body: TagCreate,
    _: AdminUser,
    db: DbSession,
) -> TagResponse:
    try:
        return await OrganisationService(db).create_tag(
            organisation_uuid,
            body.name,
            body.description,
        )
    except AppError as exc:
        raise http_error(exc) from exc


@organisations_router.get("/{organisation_uuid}/tags")
async def list_tags(
    organisation_uuid: str,
    pagination: Pagination,
    user: CurrentUser,
    db: DbSession,
) -> dict[str, object]:
    try:
        result = await OrganisationService(db).list_tags(
            user,
            organisation_uuid,
            pagination.page,
            pagination.per_page,
        )
    except AppError as exc:
        raise http_error(exc) from exc
    return paginated_payload(result)


@join_requests_router.get("")
async def list_join_requests(
    pagination: Pagination,
    _: AdminUser,
    db: DbSession,
    status: StatusFilter = None,
) -> dict[str, object]:
    try:
        result = await OrganisationService(db).list_join_requests(
            status=status,
            page=pagination.page,
            per_page=pagination.per_page,
        )
    except AppError as exc:
        raise http_error(exc) from exc
    return paginated_payload(result)


@join_requests_router.post(
    "/{request_uuid}/approve", response_model=JoinRequestResponse
)
async def approve_join_request(
    request_uuid: str,
    body: ApproveJoinRequest,
    _: AdminUser,
    db: DbSession,
) -> JoinRequestResponse:
    try:
        return await OrganisationService(db).approve_join_request(
            request_uuid, body.role
        )
    except AppError as exc:
        raise http_error(exc) from exc


@join_requests_router.post("/{request_uuid}/reject", response_model=JoinRequestResponse)
async def reject_join_request(
    request_uuid: str,
    _: AdminUser,
    db: DbSession,
) -> JoinRequestResponse:
    try:
        return await OrganisationService(db).reject_join_request(request_uuid)
    except AppError as exc:
        raise http_error(exc) from exc


@tags_router.patch("/{tag_uuid}", response_model=TagResponse)
async def update_tag(
    tag_uuid: str,
    body: TagUpdate,
    _: AdminUser,
    db: DbSession,
) -> TagResponse:
    try:
        return await OrganisationService(db).update_tag(
            tag_uuid, body.name, body.description
        )
    except AppError as exc:
        raise http_error(exc) from exc


@tags_router.delete("/{tag_uuid}")
async def delete_tag(
    tag_uuid: str,
    _: AdminUser,
    db: DbSession,
) -> dict[str, bool]:
    try:
        return await OrganisationService(db).delete_tag(tag_uuid)
    except AppError as exc:
        raise http_error(exc) from exc
