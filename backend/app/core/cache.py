import json
from typing import Any

from redis.asyncio import Redis

from app.core.config import settings

_redis: Redis | None = None
DOCUMENT_CACHE_TTL = 60
TAG_CACHE_TTL = 300


def get_redis() -> Redis:
    global _redis
    if _redis is None:
        _redis = Redis.from_url(settings.REDIS_URL, decode_responses=True)
    return _redis


def document_cache_key(document_uuid: str) -> str:
    return f"doc:{document_uuid}"


def tag_cache_key(organisation_uuid: str, page: int, per_page: int) -> str:
    return f"org:{organisation_uuid}:tags:{page}:{per_page}"


def tag_cache_prefix(organisation_uuid: str) -> str:
    return f"org:{organisation_uuid}:tags:"


async def cache_get(key: str) -> Any:
    raw = await get_redis().get(key)
    if raw is None:
        return None
    return json.loads(raw)


async def cache_set(key: str, value: Any, ttl: int) -> None:
    await get_redis().set(key, json.dumps(value), ex=ttl)


async def cache_delete(key: str) -> None:
    await get_redis().delete(key)


async def cache_delete_prefix(prefix: str) -> None:
    client = get_redis()
    keys = [key async for key in client.scan_iter(match=f"{prefix}*")]
    if keys:
        await client.delete(*keys)
