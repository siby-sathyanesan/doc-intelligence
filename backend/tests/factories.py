"""Builders for test data.

Add a `make_*` function per entity. When a row must be visible to the test,
flush it on the SAVEPOINT session. Do not call `commit()`.
"""

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, hash_password
from app.core.slug import slugify
from app.modules.organisations.models.organisation import Organisation
from app.modules.organisations.models.organisation_member import OrganisationMember
from app.modules.users.models.user import Role, User


def make_uuid() -> str:
    """Return a new string UUID for public `uuid` columns."""
    return str(uuid4())


async def make_organisation(session: AsyncSession, name: str) -> Organisation:
    organisation = Organisation(uuid=str(uuid4()), name=name, slug=slugify(name))
    session.add(organisation)
    await session.flush()
    await session.refresh(organisation)
    return organisation


async def make_user(
    session: AsyncSession,
    *,
    email: str | None = None,
    password: str = "password123",
    role: str = Role.MEMBER,
    verified: bool = True,
    organisation: Organisation | None = None,
    membership_role: str | None = None,
    full_name: str = "Test User",
) -> User:
    user = User(
        uuid=str(uuid4()),
        email=email or f"user-{uuid4()}@example.com",
        password_hash=hash_password(password),
        full_name=full_name,
        role=role,
        email_verified_at=datetime.now(UTC) if verified else None,
    )
    session.add(user)
    await session.flush()
    await session.refresh(user)
    if organisation is not None:
        org_role = membership_role
        if org_role is None:
            org_role = role if role in {Role.MEMBER, Role.VIEWER} else Role.MEMBER
        session.add(
            OrganisationMember(
                uuid=str(uuid4()),
                user_id=user.id,
                organisation_id=organisation.id,
                role=org_role,
            )
        )
        user.default_organisation_id = organisation.id
        await session.flush()
    return user


def auth_header(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user.uuid)}"}
