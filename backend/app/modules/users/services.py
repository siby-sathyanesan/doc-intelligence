import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, UnauthorizedError
from app.core.mail import send_verification_email
from app.core.security import create_access_token, hash_password, verify_password
from app.modules.organisations.repository import (
    OrganisationMemberRepository,
    OrganisationRepository,
)
from app.modules.users.schema import OrganisationMembershipResponse
from app.modules.users.models.user import Role, User
from app.modules.users.repository import EmailTokenRepository, UserRepository
from app.modules.users.schema import (
    TokenResponse,
    UserResponse,
    user_response,
)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)
        self.tokens = EmailTokenRepository(session)
        self.memberships = OrganisationMemberRepository(session)
        self.organisations = OrganisationRepository(session)

    async def register(self, email: str, password: str, full_name: str) -> UserResponse:
        if await self.users.get_by_email(email) is not None:
            raise ConflictError("Email already exists")
        user = await self.users.create(
            email=email,
            password_hash=hash_password(password),
            full_name=full_name,
            role=Role.MEMBER,
        )
        await self._issue_token(user)
        return await self._response(user)

    async def verify_email(self, token: str) -> dict[str, bool]:
        row = await self.tokens.get_active(hash_token(token))
        if row is None:
            raise UnauthorizedError("Invalid or expired token")
        user = await self.users.get_by_id(row.user_id)
        if user is None:
            raise UnauthorizedError("Invalid or expired token")
        now = datetime.now(UTC)
        user.email_verified_at = now
        row.used_at = now
        await self.users.session.flush()
        return {"verified": True}

    async def resend_verification(self, email: str) -> dict[str, bool]:
        user = await self.users.get_by_email(email)
        if user is not None and user.email_verified_at is None:
            await self._issue_token(user)
        return {"sent": True}

    async def login(self, email: str, password: str) -> TokenResponse:
        user = await self.users.get_by_email(email)
        if user is None or not verify_password(password, user.password_hash):
            raise UnauthorizedError("Invalid email or password")
        if user.email_verified_at is None:
            raise ForbiddenError("Email is not verified")
        return TokenResponse(
            access_token=create_access_token(user.uuid),
            expires_in=settings.JWT_TTL_SECONDS,
        )

    async def me(self, user: User) -> UserResponse:
        return await self._response(user)

    async def set_default_organisation(
        self,
        user: User,
        organisation_uuid: str,
    ) -> UserResponse:
        if user.role != Role.MEMBER:
            raise ForbiddenError("Only members can set a default organisation")
        organisation = await self.organisations.get_by_uuid(organisation_uuid)
        if organisation is None:
            raise NotFoundError("Organisation not found")
        if await self.memberships.get_membership(user.id, organisation.id) is None:
            raise ForbiddenError("You are not a member of that organisation")
        user.default_organisation_id = organisation.id
        await self.session.flush()
        await self.session.refresh(user)
        return await self._response(user)

    async def _issue_token(self, user: User) -> None:
        raw = secrets.token_urlsafe(32)
        expires = datetime.now(UTC) + timedelta(
            seconds=settings.VERIFICATION_TTL_SECONDS
        )
        await self.tokens.create(
            user_id=user.id,
            token_hash=hash_token(raw),
            expires_at=expires,
        )
        await send_verification_email(user.email, raw)

    async def _response(self, user: User) -> UserResponse:
        rows = await self.memberships.list_for_user(user.id)
        organisations = [
            OrganisationMembershipResponse(uuid=org_uuid, name=name, role=role)
            for org_uuid, name, role in rows
        ]
        default_organisation_uuid: str | None = None
        if user.default_organisation_id is not None:
            org = await self.organisations.get_by_id(user.default_organisation_id)
            if org is not None:
                default_organisation_uuid = org.uuid
        return user_response(user, organisations, default_organisation_uuid)
