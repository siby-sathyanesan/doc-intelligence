import asyncio
from typing import Any

import boto3  # type: ignore[import-untyped]
from botocore.exceptions import ClientError  # type: ignore[import-untyped]

from app.core.config import settings


def _client() -> Any:
    return boto3.client(
        "s3",
        endpoint_url=settings.MINIO_ENDPOINT,
        aws_access_key_id=settings.MINIO_ROOT_USER,
        aws_secret_access_key=settings.MINIO_ROOT_PASSWORD,
        region_name="us-east-1",
    )


def _ensure_bucket(client: Any) -> None:
    bucket = settings.MINIO_BUCKET
    try:
        client.head_bucket(Bucket=bucket)
    except ClientError:
        client.create_bucket(Bucket=bucket)


def _put_object(key: str, data: bytes, content_type: str) -> None:
    client = _client()
    _ensure_bucket(client)
    client.put_object(
        Bucket=settings.MINIO_BUCKET,
        Key=key,
        Body=data,
        ContentType=content_type or "application/octet-stream",
    )


def _get_object(key: str) -> bytes:
    body = _client().get_object(Bucket=settings.MINIO_BUCKET, Key=key)["Body"]
    try:
        return body.read()
    finally:
        body.close()


async def store_file(key: str, data: bytes, content_type: str) -> None:
    await asyncio.to_thread(_put_object, key, data, content_type)


async def read_file(key: str) -> bytes:
    return await asyncio.to_thread(_get_object, key)
