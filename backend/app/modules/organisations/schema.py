from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modules.organisations.models.organisation import Organisation
from app.modules.organisations.models.tag import Tag


class OrganisationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)

    @field_validator("name")
    @classmethod
    def _name(cls, value: str) -> str:
        name = value.strip()
        if not name:
            raise ValueError("Name is required")
        return name


class OrganisationUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=200)

    @field_validator("name")
    @classmethod
    def _name(cls, value: str) -> str:
        name = value.strip()
        if not name:
            raise ValueError("Name is required")
        return name


class OrganisationResponse(BaseModel):
    uuid: str
    name: str
    slug: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class JoinRequestResponse(BaseModel):
    uuid: str
    status: str
    user_email: str
    organisation_uuid: str
    organisation_name: str
    created_at: datetime


class MyOrganisationJoinStatus(BaseModel):
    membership_role: str | None
    request_status: str | None
    request_uuid: str | None


class ApproveJoinRequest(BaseModel):
    role: Literal["member", "viewer"]


class TagCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=2000)

    @field_validator("name")
    @classmethod
    def _name(cls, value: str) -> str:
        name = value.strip()
        if not name:
            raise ValueError("Name is required")
        return name


class TagUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)

    @field_validator("name")
    @classmethod
    def _name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        name = value.strip()
        if not name:
            raise ValueError("Name is required")
        return name


class TagResponse(BaseModel):
    uuid: str
    name: str
    slug: str
    description: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


def organisation_response(organisation: Organisation) -> OrganisationResponse:
    return OrganisationResponse.model_validate(organisation)


def tag_response(tag: Tag) -> TagResponse:
    return TagResponse.model_validate(tag)
