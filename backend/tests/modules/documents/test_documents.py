from unittest.mock import AsyncMock

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.models.user import Role
from tests.factories import auth_header, make_organisation, make_user


@pytest.mark.integration
@pytest.mark.asyncio
async def test_presign_rejects_oversized_file(
    client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    organisation = await make_organisation(db_session, "Upload Org")
    member = await make_user(db_session, organisation=organisation, role=Role.MEMBER)
    monkeypatch.setattr(
        "app.modules.documents.services.settings.MAX_UPLOAD_BYTES",
        100,
    )

    response = await client.post(
        "/api/v1/documents/presign",
        headers=auth_header(member),
        json={
            "name": "Notes",
            "filename": "notes.txt",
            "content_type": "text/plain",
            "size_bytes": 200,
        },
    )
    assert response.status_code == 400


@pytest.mark.integration
@pytest.mark.asyncio
async def test_presign_rejects_bad_extension(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    organisation = await make_organisation(db_session, "Upload Org")
    member = await make_user(db_session, organisation=organisation, role=Role.MEMBER)

    response = await client.post(
        "/api/v1/documents/presign",
        headers=auth_header(member),
        json={
            "name": "Bad",
            "filename": "notes.exe",
            "content_type": "application/octet-stream",
            "size_bytes": 10,
        },
    )
    assert response.status_code == 400


@pytest.mark.integration
@pytest.mark.asyncio
async def test_viewer_cannot_presign(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    organisation = await make_organisation(db_session, "Read Org")
    viewer = await make_user(
        db_session,
        organisation=organisation,
        membership_role=Role.VIEWER,
    )
    response = await client.post(
        "/api/v1/documents/presign",
        headers=auth_header(viewer),
        json={
            "name": "Notes",
            "filename": "notes.txt",
            "content_type": "text/plain",
            "size_bytes": 5,
        },
    )
    assert response.status_code == 403


@pytest.mark.integration
@pytest.mark.asyncio
async def test_complete_enqueues_processing(
    client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    organisation = await make_organisation(db_session, "Complete Org")
    member = await make_user(db_session, organisation=organisation, role=Role.MEMBER)

    async def fake_presign(_key: str, _content_type: str) -> str:
        return "http://example.com/upload"

    monkeypatch.setattr(
        "app.modules.documents.services.presign_put",
        fake_presign,
    )
    kiq = AsyncMock()
    monkeypatch.setattr("app.modules.documents.services.process_document.kiq", kiq)

    presign = await client.post(
        "/api/v1/documents/presign",
        headers=auth_header(member),
        json={
            "name": "My notes",
            "filename": "notes.txt",
            "content_type": "text/plain",
            "size_bytes": 5,
        },
    )
    assert presign.status_code == 200
    document_uuid = presign.json()["data"]["document_uuid"]

    async def fake_head(_key: str) -> dict[str, object]:
        return {"ContentLength": 5, "ContentType": "text/plain"}

    monkeypatch.setattr("app.modules.documents.services.head_object", fake_head)

    complete = await client.post(
        "/api/v1/documents/complete",
        headers=auth_header(member),
        json={
            "document_uuid": document_uuid,
            "name": "My notes",
            "filename": "notes.txt",
            "content_type": "text/plain",
            "size_bytes": 5,
        },
    )
    assert complete.status_code == 202
    assert complete.json()["data"]["name"] == "My notes"
    assert complete.json()["data"]["status"] == "pending"
    kiq.assert_awaited_once()