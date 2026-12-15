import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.models.user import Role
from tests.factories import auth_header, make_organisation, make_user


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
    orgs = me.json()["data"]["organisations"]
    assert len(orgs) == 1
    assert orgs[0]["uuid"] == organisation_uuid
    assert orgs[0]["role"] == "viewer"
    assert me.json()["data"]["role"] == "member"
    assert me.json()["data"]["default_organisation_uuid"] == organisation_uuid


@pytest.mark.integration
@pytest.mark.asyncio
async def test_member_can_join_second_organisation(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    admin = await make_user(db_session, role=Role.ADMIN, email="multi-admin@example.com")
    member = await make_user(db_session, email="multi-member@example.com")
    first = await client.post(
        "/api/v1/organisations",
        json={"name": "Org One"},
        headers=auth_header(admin),
    )
    second = await client.post(
        "/api/v1/organisations",
        json={"name": "Org Two"},
        headers=auth_header(admin),
    )
    first_uuid = first.json()["data"]["uuid"]
    second_uuid = second.json()["data"]["uuid"]

    for org_uuid in (first_uuid, second_uuid):
        req = await client.post(
            f"/api/v1/organisations/{org_uuid}/join-requests",
            headers=auth_header(member),
        )
        assert req.status_code == 201
        approved = await client.post(
            f"/api/v1/join-requests/{req.json()['data']['uuid']}/approve",
            json={"role": "member"},
            headers=auth_header(admin),
        )
        assert approved.status_code == 200

    me = await client.get("/api/v1/auth/me", headers=auth_header(member))
    data = me.json()["data"]
    uuids = {row["uuid"] for row in data["organisations"]}
    assert uuids == {first_uuid, second_uuid}
    assert data["default_organisation_uuid"] == first_uuid


@pytest.mark.integration
@pytest.mark.asyncio
async def test_set_default_organisation(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    admin = await make_user(db_session, role=Role.ADMIN, email="default-admin@example.com")
    member = await make_user(db_session, email="default-member@example.com")
    first = await client.post(
        "/api/v1/organisations",
        json={"name": "Default One"},
        headers=auth_header(admin),
    )
    second = await client.post(
        "/api/v1/organisations",
        json={"name": "Default Two"},
        headers=auth_header(admin),
    )
    first_uuid = first.json()["data"]["uuid"]
    second_uuid = second.json()["data"]["uuid"]

    for org_uuid in (first_uuid, second_uuid):
        req = await client.post(
            f"/api/v1/organisations/{org_uuid}/join-requests",
            headers=auth_header(member),
        )
        approved = await client.post(
            f"/api/v1/join-requests/{req.json()['data']['uuid']}/approve",
            json={"role": "member"},
            headers=auth_header(admin),
        )
        assert approved.status_code == 200

    patched = await client.patch(
        "/api/v1/auth/me/default-organisation",
        json={"organisation_uuid": second_uuid},
        headers=auth_header(member),
    )
    assert patched.status_code == 200
    assert patched.json()["data"]["default_organisation_uuid"] == second_uuid

    other = await client.post(
        "/api/v1/organisations",
        json={"name": "Default Three"},
        headers=auth_header(admin),
    )
    forbidden = await client.patch(
        "/api/v1/auth/me/default-organisation",
        json={"organisation_uuid": other.json()["data"]["uuid"]},
        headers=auth_header(member),
    )
    assert forbidden.status_code == 403


@pytest.mark.integration
@pytest.mark.asyncio
async def test_my_join_status_pending(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    admin = await make_user(db_session, role=Role.ADMIN, email="status-admin@example.com")
    member = await make_user(db_session, email="status-member@example.com")
    created = await client.post(
        "/api/v1/organisations",
        json={"name": "Status Org"},
        headers=auth_header(admin),
    )
    organisation_uuid = created.json()["data"]["uuid"]
    await client.post(
        f"/api/v1/organisations/{organisation_uuid}/join-requests",
        headers=auth_header(member),
    )
    status = await client.get(
        f"/api/v1/organisations/{organisation_uuid}/join-requests/me",
        headers=auth_header(member),
    )
    assert status.status_code == 200
    data = status.json()["data"]
    assert data["membership_role"] is None
    assert data["request_status"] == "pending"
    assert data["request_uuid"] is not None


@pytest.mark.integration
@pytest.mark.asyncio
async def test_reject_then_request_again(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    admin = await make_user(db_session, role=Role.ADMIN, email="reject-admin@example.com")
    member = await make_user(db_session, email="reject-member@example.com")
    created = await client.post(
        "/api/v1/organisations",
        json={"name": "Reject Org"},
        headers=auth_header(admin),
    )
    organisation_uuid = created.json()["data"]["uuid"]
    first = await client.post(
        f"/api/v1/organisations/{organisation_uuid}/join-requests",
        headers=auth_header(member),
    )
    request_uuid = first.json()["data"]["uuid"]
    rejected = await client.post(
        f"/api/v1/join-requests/{request_uuid}/reject",
        headers=auth_header(admin),
    )
    assert rejected.status_code == 200
    again = await client.post(
        f"/api/v1/organisations/{organisation_uuid}/join-requests",
        headers=auth_header(member),
    )
    assert again.status_code == 201


@pytest.mark.integration
@pytest.mark.asyncio
async def test_non_member_cannot_list_tags(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    admin = await make_user(db_session, role=Role.ADMIN, email="tag-admin@example.com")
    outsider = await make_user(db_session, email="tag-outsider@example.com")
    created = await client.post(
        "/api/v1/organisations",
        json={"name": "Tag Test Org"},
        headers=auth_header(admin),
    )
    organisation_uuid = created.json()["data"]["uuid"]

    await client.post(
        f"/api/v1/organisations/{organisation_uuid}/tags",
        json={"name": "Finance", "description": "Finance docs"},
        headers=auth_header(admin),
    )

    forbidden = await client.get(
        f"/api/v1/organisations/{organisation_uuid}/tags",
        headers=auth_header(outsider),
    )
    assert forbidden.status_code == 403


@pytest.mark.integration
@pytest.mark.asyncio
async def test_member_can_list_tags_but_not_create(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    admin = await make_user(db_session, role=Role.ADMIN, email="tag-admin2@example.com")
    organisation = await make_organisation(db_session, "Member Tag Org")
    member = await make_user(
        db_session,
        email="tag-member@example.com",
        organisation=organisation,
        membership_role=Role.MEMBER,
    )

    tag_created = await client.post(
        f"/api/v1/organisations/{organisation.uuid}/tags",
        json={"name": "Finance", "description": "Finance docs"},
        headers=auth_header(admin),
    )
    assert tag_created.status_code == 201

    listed = await client.get(
        f"/api/v1/organisations/{organisation.uuid}/tags",
        headers=auth_header(member),
    )
    assert listed.status_code == 200
    tags = listed.json()["data"]
    assert len(tags) == 1
    assert tags[0]["name"] == "Finance"

    forbidden = await client.post(
        f"/api/v1/organisations/{organisation.uuid}/tags",
        json={"name": "Blocked"},
        headers=auth_header(member),
    )
    assert forbidden.status_code == 403


@pytest.mark.integration
@pytest.mark.asyncio
async def test_admin_can_patch_and_delete_organisation(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    admin = await make_user(db_session, role=Role.ADMIN, email="org-crud-admin@example.com")
    member = await make_user(db_session, email="org-crud-member@example.com")
    created = await client.post(
        "/api/v1/organisations",
        json={"name": "Patch Me Org"},
        headers=auth_header(admin),
    )
    assert created.status_code == 201
    organisation_uuid = created.json()["data"]["uuid"]

    forbidden_patch = await client.patch(
        f"/api/v1/organisations/{organisation_uuid}",
        json={"name": "Hacked"},
        headers=auth_header(member),
    )
    assert forbidden_patch.status_code == 403

    forbidden_delete = await client.delete(
        f"/api/v1/organisations/{organisation_uuid}",
        headers=auth_header(member),
    )
    assert forbidden_delete.status_code == 403

    patched = await client.patch(
        f"/api/v1/organisations/{organisation_uuid}",
        json={"name": "Renamed Office"},
        headers=auth_header(admin),
    )
    assert patched.status_code == 200
    assert patched.json()["data"]["name"] == "Renamed Office"
    assert patched.json()["data"]["slug"] == "renamed-office"

    tagged = await client.post(
        f"/api/v1/organisations/{organisation_uuid}/tags",
        json={"name": "Blocked delete", "description": ""},
        headers=auth_header(admin),
    )
    assert tagged.status_code == 201

    blocked = await client.delete(
        f"/api/v1/organisations/{organisation_uuid}",
        headers=auth_header(admin),
    )
    assert blocked.status_code == 409

    tag_uuid = tagged.json()["data"]["uuid"]
    removed_tag = await client.delete(
        f"/api/v1/tags/{tag_uuid}",
        headers=auth_header(admin),
    )
    assert removed_tag.status_code == 200

    deleted = await client.delete(
        f"/api/v1/organisations/{organisation_uuid}",
        headers=auth_header(admin),
    )
    assert deleted.status_code == 200
    assert deleted.json()["data"]["deleted"] is True

    missing = await client.get(
        f"/api/v1/organisations/{organisation_uuid}",
        headers=auth_header(admin),
    )
    assert missing.status_code == 404