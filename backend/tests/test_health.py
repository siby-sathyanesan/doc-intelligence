import pytest
from httpx import AsyncClient


@pytest.mark.integration
@pytest.mark.asyncio
async def test_health(client: AsyncClient) -> None:
    response = await client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"] == {"status": "ok"}
    assert body["errors"] == []
    request_meta = body["meta"]["request"]
    assert request_meta["method"] == "GET"
    assert request_meta["endpoint"] == "/health"
    assert request_meta["status_code"] == 200
    assert isinstance(request_meta["duration"], float)
    assert isinstance(body["meta"]["timestamp"], str)
