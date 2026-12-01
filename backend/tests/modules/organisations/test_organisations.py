import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.models.user import Role
from tests.factories import auth_header, make_user


@pytest.mark.integration
@pytest.mark.asyncio
async def test_member_cannot_create_organisation(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    member = await make_user(db_session)
    response = await client.post(
        "/api/v1/organisations",
        json={"name": "Secret Org"},
        headers=auth_header(member),
    )
    assert response.status_code == 403


@pytest.mark.integration
@pytest.mark.asyncio
async def test_admin_approval_assigns_member(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    admin = await make_user(db_session, role=Role.ADMIN, email="approver@example.com")
    member = await make_user(db_session, email="joiner@example.com")
    created = await client.post(
        "/api/v1/organisations",
        json={"name": "North Office"},
        headers=auth_header(admin),
    )
    assert created.status_code == 201
    organisation_uuid = created.json()["data"]["uuid"]

    requested = await client.post(
        f"/api/v1/organisations/{organisation_uuid}/join-requests",
        headers=auth_header(member),
    )
    assert requested.status_code == 201
    request_uuid = requested.json()["data"]["uuid"]

    approved = await client.post(
        f"/api/v1/join-requests/{request_uuid}/approve",
        json={"role": "viewer"},
        headers=auth_header(admin),
    )
    assert approved.status_code == 200
    assert approved.json()["data"]["status"] == "approved"

    me = await client.get("/api/v1/auth/me", headers=auth_header(member))
    assert me.status_code == 200
    assert me.json()["data"]["organisation_uuid"] == organisation_uuid
    assert me.json()["data"]["role"] == "viewer"
