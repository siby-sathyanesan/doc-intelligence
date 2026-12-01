import json
import math
import time
from datetime import UTC, datetime
from typing import Any

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

_SKIP_PATHS = {"/openapi.json"}
_SKIP_PREFIXES = ("/docs", "/redoc")
_PAGINATION_KEYS = frozenset({"items", "_total", "_page", "_per_page"})
_VALIDATION_LOC_PREFIXES = frozenset({"body", "query", "path", "header", "cookie"})


def _timestamp() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S.%f+00:00")


def _should_skip(path: str) -> bool:
    if path in _SKIP_PATHS:
        return True
    return any(
        path == prefix or path.startswith(f"{prefix}/") for prefix in _SKIP_PREFIXES
    )


def _pagination_meta(
    total: int, items: object, per_page: int, page: int
) -> dict[str, int]:
    result_count = len(items) if isinstance(items, list) else 0
    total_pages = math.ceil(total / per_page) if total > 0 and per_page > 0 else 0
    return {
        "total_items_count": total,
        "result_items_count": result_count,
        "per_page": per_page,
        "current_page": page,
        "total_pages": total_pages,
    }


def _split_payload(payload: Any) -> tuple[Any, dict[str, int] | None]:
    if not isinstance(payload, dict) or not _PAGINATION_KEYS.issubset(payload):
        return payload, None
    items = payload["items"]
    pagination = _pagination_meta(
        total=int(payload["_total"]),
        items=items,
        per_page=int(payload["_per_page"]),
        page=int(payload["_page"]),
    )
    return items, pagination


def _field_from_loc(loc: object) -> str | None:
    if not isinstance(loc, (list, tuple)):
        return None
    parts = [str(part) for part in loc if str(part) not in _VALIDATION_LOC_PREFIXES]
    if not parts:
        return None
    return ".".join(parts)


def _error_entries(payload: Any) -> list[dict[str, str | None]]:
    detail = payload.get("detail") if isinstance(payload, dict) else payload
    if isinstance(detail, list):
        entries: list[dict[str, str | None]] = []
        for item in detail:
            if isinstance(item, dict):
                message = item.get("msg") or item.get("message") or "Invalid value"
                entries.append(
                    {"field": _field_from_loc(item.get("loc")), "message": str(message)}
                )
            else:
                entries.append({"field": None, "message": str(item)})
        return entries or [{"field": None, "message": "Request failed"}]
    if detail is None:
        return [{"field": None, "message": "Request failed"}]
    return [{"field": None, "message": str(detail)}]


def _envelope(
    *,
    success: bool,
    data: Any,
    errors: list[dict[str, str | None]],
    method: str,
    endpoint: str,
    status_code: int,
    duration: float,
    pagination: dict[str, int] | None = None,
) -> dict[str, Any]:
    request_meta: dict[str, Any] = {
        "method": method,
        "endpoint": endpoint,
        "status_code": status_code,
        "duration": round(duration, 6),
    }
    meta: dict[str, Any] = {"request": request_meta, "timestamp": _timestamp()}
    if pagination is not None:
        meta["pagination"] = pagination
    return {
        "success": success,
        "data": data,
        "meta": meta,
        "errors": errors,
    }


class ResponseWrapperMiddleware(BaseHTTPMiddleware):
    """Wrap JSON responses in the standard success/data/meta/errors envelope."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        if _should_skip(request.url.path):
            return await call_next(request)

        started = time.perf_counter()
        response = await call_next(request)
        duration = time.perf_counter() - started

        content_type = response.headers.get("content-type", "")
        if "application/json" not in content_type:
            return response
        if response.status_code in {204, 304} or 300 <= response.status_code < 400:
            return response

        body = b""
        async for chunk in response.body_iterator:
            body += chunk

        if not body:
            payload: Any = None
        else:
            try:
                payload = json.loads(body)
            except json.JSONDecodeError:
                headers = {
                    key: value
                    for key, value in response.headers.items()
                    if key.lower() != "content-length"
                }
                return Response(
                    content=body,
                    status_code=response.status_code,
                    headers=headers,
                    media_type=response.media_type,
                    background=response.background,
                )

        success = response.status_code < 400
        pagination: dict[str, int] | None = None
        if success:
            data, pagination = _split_payload(payload)
            errors: list[dict[str, str | None]] = []
        else:
            data = []
            errors = _error_entries(payload)

        wrapped = JSONResponse(
            content=_envelope(
                success=success,
                data=data,
                errors=errors,
                method=request.method,
                endpoint=request.url.path,
                status_code=response.status_code,
                duration=duration,
                pagination=pagination,
            ),
            status_code=response.status_code,
            background=response.background,
        )
        for key, value in response.headers.items():
            if key.lower() not in {"content-length", "content-type"}:
                wrapped.headers[key] = value
        return wrapped
