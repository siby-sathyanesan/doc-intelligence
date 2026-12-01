from unittest.mock import AsyncMock

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.models.user import Role
from tests.factories import auth_header, make_organisation, make_user


@pytest.mark.integration
@pytest.mark.asyncio
async def test_member_upload_enqueues_processing(
    client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    organisation = await make_organisation(db_session, "Upload Org")
    member = await make_user(db_session, organisation=organisation, role=Role.MEMBER)

    async def fake_store(_key: str, _data: bytes, _content_type: str) -> None:
        return None

    kiq = AsyncMock()
    monkeypatch.setattr("app.modules.documents.services.store_file", fake_store)
    monkeypatch.setattr("app.modules.documents.services.process_document.kiq", kiq)

    response = await client.post(
        "/api/v1/documents",
        headers=auth_header(member),
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert response.status_code == 202
    assert response.json()["data"]["status"] == "pending"
    kiq.assert_awaited_once()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_viewer_cannot_upload(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    organisation = await make_organisation(db_session, "Read Org")
    viewer = await make_user(db_session, organisation=organisation, role=Role.VIEWER)
    response = await client.post(
        "/api/v1/documents",
        headers=auth_header(viewer),
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert response.status_code == 403
