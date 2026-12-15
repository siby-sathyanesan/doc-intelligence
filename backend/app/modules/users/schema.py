from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modules.users.models.user import User


def normalize_email(value: str) -> str:
    email = value.strip().lower()
    if email.count("@") != 1 or email.startswith("@") or email.endswith("@"):
        raise ValueError("Invalid email")
    local, domain = email.split("@")
    if not local or "." not in domain:
        raise ValueError("Invalid email")
    return email


class RegisterRequest(BaseModel):
    email: str
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=200)

    @field_validator("email")
    @classmethod
    def _email(cls, value: str) -> str:
        return normalize_email(value)

    @field_validator("full_name")
    @classmethod
    def _name(cls, value: str) -> str:
        name = value.strip()
        if not name:
            raise ValueError("Name is required")
        return name


class LoginRequest(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def _email(cls, value: str) -> str:
        return normalize_email(value)


class VerifyEmailRequest(BaseModel):
    token: str = Field(min_length=1)


class ResendVerificationRequest(BaseModel):
    email: str

    @field_validator("email")
    @classmethod
    def _email(cls, value: str) -> str:
        return normalize_email(value)


class OrganisationMembershipResponse(BaseModel):
    uuid: str
    name: str
    role: str


class DefaultOrganisationRequest(BaseModel):
    organisation_uuid: str = Field(min_length=1)


class UserResponse(BaseModel):
    uuid: str
    email: str
    full_name: str
    role: str
    email_verified: bool
    organisations: list[OrganisationMembershipResponse]
    default_organisation_uuid: str | None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


def user_response(
    user: User,
    organisations: list[OrganisationMembershipResponse],
    default_organisation_uuid: str | None,
) -> UserResponse:
    return UserResponse(
        uuid=user.uuid,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        email_verified=user.email_verified_at is not None,
        organisations=organisations,
        default_organisation_uuid=default_organisation_uuid,
        created_at=user.created_at,
    )
