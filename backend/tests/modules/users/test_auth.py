import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from tests.factories import make_user


@pytest.mark.integration
@pytest.mark.asyncio
async def test_register_verify_and_login(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: list[str] = []

    async def fake_send(_email: str, token: str) -> None:
        captured.append(token)

    monkeypatch.setattr(
        "app.modules.users.services.send_verification_email",
        fake_send,
    )
    register = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "person@example.com",
            "password": "password123",
            "full_name": "Pat Person",
        },
    )
    assert register.status_code == 201
    assert register.json()["data"]["email_verified"] is False

    verify = await client.post(
        "/api/v1/auth/verify-email",
        json={"token": captured[0]},
    )
    assert verify.status_code == 200

    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "person@example.com", "password": "password123"},
    )
    assert login.status_code == 200
    token = login.json()["data"]["access_token"]

    me = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me.status_code == 200
    assert me.json()["data"]["email"] == "person@example.com"
    assert me.json()["data"]["role"] == "member"


@pytest.mark.integration
@pytest.mark.asyncio
async def test_unverified_user_cannot_login(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    await make_user(db_session, email="pending@example.com", verified=False)
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "pending@example.com", "password": "password123"},
    )
    assert response.status_code == 403
