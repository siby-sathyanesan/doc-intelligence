import asyncio
import json
import logging
import time
from pathlib import Path
from typing import Any

import boto3  # type: ignore[import-untyped]
from botocore.config import Config  # type: ignore[import-untyped]
from botocore.exceptions import ClientError  # type: ignore[import-untyped]

from app.core.config import settings

_PRESIGN_EXPIRY = 3600
logger = logging.getLogger(__name__)
_DEBUG_LOG = Path(__file__).resolve().parents[3] / ".cursor" / "debug-e2259e.log"


def _agent_log(hypothesis_id: str, location: str, message: str, data: dict[str, object]) -> None:
    # region agent log
    payload = {
        "sessionId": "e2259e",
        "hypothesisId": hypothesis_id,
        "location": location,
        "message": message,
        "data": data,
        "timestamp": int(time.time() * 1000),
    }
    try:
        _DEBUG_LOG.parent.mkdir(parents=True, exist_ok=True)
        with _DEBUG_LOG.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload) + "\n")
    except OSError:
        logger.info("agent_debug %s", json.dumps(payload))
    # endregion


def _client_kwargs(*, endpoint_url: str | None) -> dict[str, Any]:
    kwargs: dict[str, Any] = {
        "aws_access_key_id": settings.MINIO_ROOT_USER,
        "aws_secret_access_key": settings.MINIO_ROOT_PASSWORD,
        "region_name": "us-east-1",
    }
    if endpoint_url:
        kwargs["endpoint_url"] = endpoint_url
        kwargs["config"] = Config(s3={"addressing_style": "path"})
    return kwargs


def _internal_client() -> Any:
    internal = settings.MINIO_ENDPOINT.strip() or None
    return boto3.client("s3", **_client_kwargs(endpoint_url=internal))


def _public_client() -> Any:
    public = settings.MINIO_PUBLIC_ENDPOINT.strip() or None
    internal = settings.MINIO_ENDPOINT.strip() or None
    endpoint = public if public else internal
    return boto3.client("s3", **_client_kwargs(endpoint_url=endpoint))


def _ensure_bucket(client: Any) -> None:
    bucket = settings.MINIO_BUCKET
    try:
        client.head_bucket(Bucket=bucket)
    except ClientError:
        client.create_bucket(Bucket=bucket)


def _ensure_bucket_cors(client: Any) -> None:
    origins = [
        origin.strip()
        for origin in settings.CORS_ORIGINS.split(",")
        if origin.strip()
    ]
    if not origins:
        return
    bucket = settings.MINIO_BUCKET
    try:
        client.put_bucket_cors(
            Bucket=bucket,
            CORSConfiguration={
                "CORSRules": [
                    {
                        "AllowedHeaders": ["*"],
                        "AllowedMethods": ["GET", "PUT", "HEAD"],
                        "AllowedOrigins": origins,
                        "ExposeHeaders": ["ETag"],
                        "MaxAgeSeconds": 3600,
                    }
                ]
            },
        )
    except ClientError:
        pass


def _put_object(key: str, data: bytes, content_type: str) -> None:
    client = _internal_client()
    _ensure_bucket(client)
    client.put_object(
        Bucket=settings.MINIO_BUCKET,
        Key=key,
        Body=data,
        ContentType=content_type or "application/octet-stream",
    )


def _get_object(key: str) -> bytes:
    body = _internal_client().get_object(Bucket=settings.MINIO_BUCKET, Key=key)[
        "Body"
    ]
    try:
        return body.read()
    finally:
        body.close()


def _presign_put(key: str, content_type: str) -> str:
    internal = _internal_client()
    public = _public_client()
    _agent_log(
        "A",
        "storage.py:_presign_put",
        "presign endpoints",
        {
            "internal_endpoint": settings.MINIO_ENDPOINT,
            "public_endpoint": settings.MINIO_PUBLIC_ENDPOINT,
            "key": key,
        },
    )
    _ensure_bucket(internal)
    _ensure_bucket_cors(internal)
    upload_url = public.generate_presigned_url(
        "put_object",
        Params={
            "Bucket": settings.MINIO_BUCKET,
            "Key": key,
            "ContentType": content_type or "application/octet-stream",
        },
        ExpiresIn=_PRESIGN_EXPIRY,
    )
    _agent_log(
        "A",
        "storage.py:_presign_put",
        "presign ok",
        {"upload_url_host": upload_url.split("/")[2] if "://" in upload_url else ""},
    )
    return upload_url


def _head_object(key: str) -> dict[str, Any]:
    client = _internal_client()
    return client.head_object(Bucket=settings.MINIO_BUCKET, Key=key)


async def store_file(key: str, data: bytes, content_type: str) -> None:
    await asyncio.to_thread(_put_object, key, data, content_type)


async def read_file(key: str) -> bytes:
    return await asyncio.to_thread(_get_object, key)


async def presign_put(key: str, content_type: str) -> str:
    return await asyncio.to_thread(_presign_put, key, content_type)


async def head_object(key: str) -> dict[str, Any]:
    return await asyncio.to_thread(_head_object, key)