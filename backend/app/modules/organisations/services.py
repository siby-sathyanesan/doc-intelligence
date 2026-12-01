from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import (
    TAG_CACHE_TTL,
    cache_delete_prefix,
    cache_get,
    cache_set,
    tag_cache_key,
    tag_cache_prefix,
)
from app.core.exceptions import (
    BadRequestError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.core.pagination import PaginatedResult
from app.core.slug import slugify
from app.modules.documents.repository import DocumentRepository
from app.modules.organisations.models.join_request import JoinRequestStatus
from app.modules.organisations.models.organisation import Organisation
from app.modules.organisations.repository import (
    JoinRequestRepository,
    OrganisationRepository,
    TagRepository,
)
from app.modules.organisations.schema import (
    JoinRequestResponse,
    OrganisationResponse,
    TagResponse,
    organisation_response,
    tag_response,
)
from app.modules.users.models.user import Role, User
from app.modules.users.repository import UserRepository


class OrganisationService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.organisations = OrganisationRepository(session)
        self.joins = JoinRequestRepository(session)
        self.tags = TagRepository(session)
        self.users = UserRepository(session)
        self.documents = DocumentRepository(session)

    async def create_organisation(self, name: str) -> OrganisationResponse:
        slug = slugify(name)
        if await self.organisations.get_by_slug(slug) is not None:
            raise ConflictError("An organisation with that name already exists")
        organisation = await self.organisations.create(name=name, slug=slug)
        return organisation_response(organisation)

    async def list_organisations(
        self,
        page: int,
        per_page: int,
    ) -> PaginatedResult[OrganisationResponse]:
        skip = (page - 1) * per_page
        rows = await self.organisations.list_page(skip, per_page)
        total = await self.organisations.count()
        return PaginatedResult(
            items=[organisation_response(row) for row in rows],
            total=total,
            page=page,
            per_page=per_page,
        )

    async def get_organisation(self, organisation_uuid: str) -> OrganisationResponse:
        organisation = await self.organisations.get_by_uuid(organisation_uuid)
        if organisation is None:
            raise NotFoundError("Organisation not found")
        return organisation_response(organisation)

    async def request_join(
        self,
        user: User,
        organisation_uuid: str,
    ) -> JoinRequestResponse:
        if user.role == Role.ADMIN:
            raise ForbiddenError("Admins cannot request to join an organisation")
        if user.organisation_id is not None:
            raise ConflictError("User already belongs to an organisation")
        if await self.joins.get_pending_for_user(user.id) is not None:
            raise ConflictError("A join request is already pending")
        organisation = await self.organisations.get_by_uuid(organisation_uuid)
        if organisation is None:
            raise NotFoundError("Organisation not found")
        row = await self.joins.create(user_id=user.id, organisation_id=organisation.id)
        return JoinRequestResponse(
            uuid=row.uuid,
            status=row.status,
            user_email=user.email,
            organisation_uuid=organisation.uuid,
            created_at=row.created_at,
        )

    async def list_join_requests(
        self,
        *,
        status: str | None,
        page: int,
        per_page: int,
    ) -> PaginatedResult[JoinRequestResponse]:
        if status is not None and status not in {
            item.value for item in JoinRequestStatus
        }:
            raise BadRequestError("Unknown join request status")
        skip = (page - 1) * per_page
        rows = await self.joins.list_page(status=status, skip=skip, limit=per_page)
        total = await self.joins.count(status)
        items = [
            JoinRequestResponse(
                uuid=request.uuid,
                status=request.status,
                user_email=email,
                organisation_uuid=organisation_uuid,
                created_at=request.created_at,
            )
            for request, email, organisation_uuid in rows
        ]
        return PaginatedResult(items=items, total=total, page=page, per_page=per_page)

    async def approve_join_request(
        self,
        request_uuid: str,
        role: str,
    ) -> JoinRequestResponse:
        return await self._decide(request_uuid, JoinRequestStatus.APPROVED, role)

    async def reject_join_request(self, request_uuid: str) -> JoinRequestResponse:
        return await self._decide(request_uuid, JoinRequestStatus.REJECTED, None)

    async def _decide(
        self,
        request_uuid: str,
        status: JoinRequestStatus,
        role: str | None,
    ) -> JoinRequestResponse:
        row = await self.joins.get_by_uuid(request_uuid)
        if row is None:
            raise NotFoundError("Join request not found")
        if row.status != JoinRequestStatus.PENDING:
            raise ConflictError("Join request is not pending")
        user = await self.users.get_by_id(row.user_id)
        organisation = await self.organisations.get_by_id(row.organisation_id)
        if user is None or organisation is None:
            raise NotFoundError("Join request not found")
        if status is JoinRequestStatus.APPROVED:
            if user.role == Role.ADMIN:
                raise ConflictError("Admins are not assigned through join requests")
            if user.organisation_id is not None:
                raise ConflictError("User already belongs to an organisation")
            user.role = role or Role.MEMBER
            user.organisation_id = organisation.id
        row.status = status
        await self.session.flush()
        return JoinRequestResponse(
            uuid=row.uuid,
            status=row.status,
            user_email=user.email,
            organisation_uuid=organisation.uuid,
            created_at=row.created_at,
        )

    async def create_tag(
        self,
        organisation_uuid: str,
        name: str,
        description: str,
    ) -> TagResponse:
        organisation = await self._organisation(organisation_uuid)
        slug = slugify(name)
        if await self.tags.get_by_slug(organisation.id, slug) is not None:
            raise ConflictError("A tag with that name already exists")
        tag = await self.tags.create(
            organisation_id=organisation.id,
            name=name,
            slug=slug,
            description=description,
        )
        await cache_delete_prefix(tag_cache_prefix(organisation.uuid))
        return tag_response(tag)

    async def list_tags(
        self,
        organisation_uuid: str,
        page: int,
        per_page: int,
    ) -> PaginatedResult[TagResponse]:
        organisation = await self._organisation(organisation_uuid)
        key = tag_cache_key(organisation.uuid, page, per_page)
        cached = await cache_get(key)
        if isinstance(cached, dict) and "items" in cached and "total" in cached:
            items = [TagResponse.model_validate(item) for item in cached["items"]]
            return PaginatedResult(
                items=items,
                total=int(cached["total"]),
                page=page,
                per_page=per_page,
            )
        skip = (page - 1) * per_page
        rows = await self.tags.list_page(organisation.id, skip, per_page)
        total = await self.tags.count_for_organisation(organisation.id)
        items = [tag_response(row) for row in rows]
        await cache_set(
            key,
            {
                "items": [item.model_dump(mode="json") for item in items],
                "total": total,
            },
            TAG_CACHE_TTL,
        )
        return PaginatedResult(items=items, total=total, page=page, per_page=per_page)

    async def update_tag(
        self,
        tag_uuid: str,
        name: str | None,
        description: str | None,
    ) -> TagResponse:
        tag = await self.tags.get_by_uuid(tag_uuid)
        if tag is None:
            raise NotFoundError("Tag not found")
        if name is not None:
            slug = slugify(name)
            existing = await self.tags.get_by_slug(tag.organisation_id, slug)
            if existing is not None and existing.id != tag.id:
                raise ConflictError("A tag with that name already exists")
            tag.name = name
            tag.slug = slug
        if description is not None:
            tag.description = description
        await self.session.flush()
        await self.session.refresh(tag)
        organisation = await self.organisations.get_by_id(tag.organisation_id)
        if organisation is not None:
            await cache_delete_prefix(tag_cache_prefix(organisation.uuid))
        return tag_response(tag)

    async def delete_tag(self, tag_uuid: str) -> dict[str, bool]:
        tag = await self.tags.get_by_uuid(tag_uuid)
        if tag is None:
            raise NotFoundError("Tag not found")
        if await self.documents.count_tag_links(tag.id) > 0:
            raise ConflictError("Tag is used by a document")
        organisation = await self.organisations.get_by_id(tag.organisation_id)
        await self.session.delete(tag)
        await self.session.flush()
        if organisation is not None:
            await cache_delete_prefix(tag_cache_prefix(organisation.uuid))
        return {"deleted": True}

    async def _organisation(self, organisation_uuid: str) -> Organisation:
        organisation = await self.organisations.get_by_uuid(organisation_uuid)
        if organisation is None:
            raise NotFoundError("Organisation not found")
        return organisation
