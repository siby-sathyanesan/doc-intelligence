from collections.abc import Sequence
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.organisations.models.join_request import (
    JoinRequest,
    JoinRequestStatus,
)
from app.modules.organisations.models.organisation import Organisation
from app.modules.organisations.models.organisation_member import OrganisationMember
from app.modules.organisations.models.tag import Tag
from app.modules.users.models.user import User


class OrganisationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, organisation_id: int) -> Organisation | None:
        result = await self.session.execute(
            select(Organisation).where(Organisation.id == organisation_id)
        )
        return result.scalar_one_or_none()

    async def get_by_uuid(self, organisation_uuid: str) -> Organisation | None:
        result = await self.session.execute(
            select(Organisation).where(Organisation.uuid == organisation_uuid)
        )
        return result.scalar_one_or_none()

    async def get_by_slug(self, slug: str) -> Organisation | None:
        result = await self.session.execute(
            select(Organisation).where(Organisation.slug == slug)
        )
        return result.scalar_one_or_none()

    async def create(self, *, name: str, slug: str) -> Organisation:
        organisation = Organisation(uuid=str(uuid4()), name=name, slug=slug)
        self.session.add(organisation)
        await self.session.flush()
        await self.session.refresh(organisation)
        return organisation

    async def list_page(self, skip: int, limit: int) -> Sequence[Organisation]:
        result = await self.session.execute(
            select(Organisation).order_by(Organisation.name).offset(skip).limit(limit)
        )
        return result.scalars().all()

    async def count(self) -> int:
        result = await self.session.execute(
            select(func.count()).select_from(Organisation)
        )
        return int(result.scalar_one())

    async def count_users(self, organisation_id: int) -> int:
        result = await self.session.execute(
            select(func.count())
            .select_from(OrganisationMember)
            .where(OrganisationMember.organisation_id == organisation_id)
        )
        return int(result.scalar_one())

    async def count_join_requests(self, organisation_id: int) -> int:
        result = await self.session.execute(
            select(func.count())
            .select_from(JoinRequest)
            .where(JoinRequest.organisation_id == organisation_id)
        )
        return int(result.scalar_one())


class JoinRequestRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_pending_for_user_and_org(
        self,
        user_id: int,
        organisation_id: int,
    ) -> JoinRequest | None:
        result = await self.session.execute(
            select(JoinRequest).where(
                JoinRequest.user_id == user_id,
                JoinRequest.organisation_id == organisation_id,
                JoinRequest.status == JoinRequestStatus.PENDING,
            )
        )
        return result.scalar_one_or_none()

    async def get_latest_for_user_and_org(
        self,
        user_id: int,
        organisation_id: int,
    ) -> JoinRequest | None:
        result = await self.session.execute(
            select(JoinRequest)
            .where(
                JoinRequest.user_id == user_id,
                JoinRequest.organisation_id == organisation_id,
            )
            .order_by(JoinRequest.created_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def get_by_uuid(self, request_uuid: str) -> JoinRequest | None:
        result = await self.session.execute(
            select(JoinRequest).where(JoinRequest.uuid == request_uuid)
        )
        return result.scalar_one_or_none()

    async def create(self, *, user_id: int, organisation_id: int) -> JoinRequest:
        row = JoinRequest(
            uuid=str(uuid4()),
            user_id=user_id,
            organisation_id=organisation_id,
            status="pending",
        )
        self.session.add(row)
        await self.session.flush()
        await self.session.refresh(row)
        return row

    async def list_page(
        self,
        *,
        status: str | None,
        skip: int,
        limit: int,
    ) -> list[tuple[JoinRequest, str, str, str]]:
        statement = (
            select(JoinRequest, User.email, Organisation.uuid, Organisation.name)
            .join(User, User.id == JoinRequest.user_id)
            .join(Organisation, Organisation.id == JoinRequest.organisation_id)
            .order_by(JoinRequest.created_at.desc())
        )
        if status is not None:
            statement = statement.where(JoinRequest.status == status)
        result = await self.session.execute(statement.offset(skip).limit(limit))
        return list(result.tuples().all())

    async def count(self, status: str | None) -> int:
        statement = select(func.count()).select_from(JoinRequest)
        if status is not None:
            statement = statement.where(JoinRequest.status == status)
        result = await self.session.execute(statement)
        return int(result.scalar_one())


class OrganisationMemberRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_membership(
        self,
        user_id: int,
        organisation_id: int,
    ) -> OrganisationMember | None:
        result = await self.session.execute(
            select(OrganisationMember).where(
                OrganisationMember.user_id == user_id,
                OrganisationMember.organisation_id == organisation_id,
            )
        )
        return result.scalar_one_or_none()

    async def create(
        self,
        *,
        user_id: int,
        organisation_id: int,
        role: str,
    ) -> OrganisationMember:
        row = OrganisationMember(
            uuid=str(uuid4()),
            user_id=user_id,
            organisation_id=organisation_id,
            role=role,
        )
        self.session.add(row)
        await self.session.flush()
        await self.session.refresh(row)
        return row

    async def list_for_user(
        self,
        user_id: int,
    ) -> list[tuple[str, str, str]]:
        result = await self.session.execute(
            select(Organisation.uuid, Organisation.name, OrganisationMember.role)
            .join(
                Organisation,
                Organisation.id == OrganisationMember.organisation_id,
            )
            .where(OrganisationMember.user_id == user_id)
            .order_by(Organisation.name)
        )
        return list(result.tuples().all())

    async def list_organisation_ids_for_user(
        self,
        user_id: int,
        *,
        roles: set[str] | None = None,
    ) -> list[int]:
        statement = select(OrganisationMember.organisation_id).where(
            OrganisationMember.user_id == user_id
        )
        if roles is not None:
            statement = statement.where(OrganisationMember.role.in_(roles))
        result = await self.session.execute(statement)
        return list(result.scalars().all())


class TagRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_uuid(self, tag_uuid: str) -> Tag | None:
        result = await self.session.execute(select(Tag).where(Tag.uuid == tag_uuid))
        return result.scalar_one_or_none()

    async def get_by_slug(self, organisation_id: int, slug: str) -> Tag | None:
        result = await self.session.execute(
            select(Tag).where(Tag.organisation_id == organisation_id, Tag.slug == slug)
        )
        return result.scalar_one_or_none()

    async def list_for_organisation(self, organisation_id: int) -> Sequence[Tag]:
        result = await self.session.execute(
            select(Tag).where(Tag.organisation_id == organisation_id).order_by(Tag.name)
        )
        return result.scalars().all()

    async def list_page(
        self,
        organisation_id: int,
        skip: int,
        limit: int,
    ) -> Sequence[Tag]:
        result = await self.session.execute(
            select(Tag)
            .where(Tag.organisation_id == organisation_id)
            .order_by(Tag.name)
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def count_for_organisation(self, organisation_id: int) -> int:
        result = await self.session.execute(
            select(func.count())
            .select_from(Tag)
            .where(Tag.organisation_id == organisation_id)
        )
        return int(result.scalar_one())

    async def create(
        self,
        *,
        organisation_id: int,
        name: str,
        slug: str,
        description: str,
    ) -> Tag:
        tag = Tag(
            uuid=str(uuid4()),
            organisation_id=organisation_id,
            name=name,
            slug=slug,
            description=description,
        )
        self.session.add(tag)
        await self.session.flush()
        await self.session.refresh(tag)
        return tag
