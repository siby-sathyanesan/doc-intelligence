"""Report task lifecycle to taskiq-dashboard via httpx (zapros breaks under uvloop on Py 3.13)."""

import asyncio
import logging
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urljoin

import httpx
from taskiq.abc.middleware import TaskiqMiddleware
from taskiq.message import TaskiqMessage
from taskiq.result import TaskiqResult

from app.core.config import settings

logger = logging.getLogger(__name__)


class HttpxDashboardMiddleware(TaskiqMiddleware):
    """Same contract as taskiq_dashboard DashboardMiddleware, using httpx for the worker event loop."""

    def __init__(
        self,
        url: str,
        api_token: str,
        timeout: float = 5.0,
        broker_name: str = "default_broker",
    ) -> None:
        super().__init__()
        self.url = url
        self.timeout = timeout
        self.api_token = api_token
        self.broker_name = broker_name
        self._pending: set[asyncio.Task[Any]] = set()
        self._client: httpx.AsyncClient | None = None

    @staticmethod
    def _now_iso() -> str:
        return datetime.now(UTC).replace(tzinfo=None).isoformat()

    def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=self.timeout)
        return self._client

    async def startup(self) -> None:
        self._client = self._get_client()

    async def shutdown(self) -> None:
        if self._pending:
            await asyncio.gather(*self._pending, return_exceptions=True)
        if self._client is not None:
            await self._client.aclose()

    def _done(self, task: asyncio.Task[Any]) -> None:
        self._pending.discard(task)
        if task.cancelled():
            return
        if exc := task.exception():
            logger.exception("taskiq dashboard POST failed", exc_info=exc)

    async def _spawn_request(self, endpoint: str, payload: dict[str, Any]) -> None:
        async def _send() -> None:
            client = self._get_client()
            try:
                resp = await client.post(
                    urljoin(self.url, endpoint),
                    headers={"access-token": self.api_token},
                    json=payload,
                )
                resp.raise_for_status()
            except httpx.HTTPError:
                logger.exception("taskiq dashboard POST %s failed", endpoint)

        task = asyncio.create_task(_send())
        self._pending.add(task)
        task.add_done_callback(self._done)

    async def post_send(self, message: TaskiqMessage) -> None:
        dict_message: dict[str, Any] = message.model_dump(mode="json")
        await self._spawn_request(
            f"api/tasks/{message.task_id}/queued",
            {
                "args": dict_message["args"],
                "kwargs": dict_message["kwargs"],
                "labels": dict_message["labels"],
                "queuedAt": self._now_iso(),
                "taskName": message.task_name,
                "worker": self.broker_name,
            },
        )

    async def pre_execute(self, message: TaskiqMessage) -> TaskiqMessage:
        dict_message: dict[str, Any] = message.model_dump(mode="json")
        await self._spawn_request(
            f"api/tasks/{message.task_id}/started",
            {
                "args": dict_message["args"],
                "kwargs": dict_message["kwargs"],
                "labels": dict_message["labels"],
                "startedAt": self._now_iso(),
                "taskName": message.task_name,
                "worker": self.broker_name,
            },
        )
        return message

    async def post_execute(
        self,
        message: TaskiqMessage,
        result: TaskiqResult[Any],
    ) -> None:
        dict_result: dict[str, Any] = result.model_dump(mode="json")
        await self._spawn_request(
            f"api/tasks/{message.task_id}/executed",
            {
                "finishedAt": self._now_iso(),
                "executionTime": result.execution_time,
                "error": None if result.error is None else repr(result.error),
                "returnValue": {"return_value": dict_result["return_value"]},
            },
        )


def dashboard_middleware() -> HttpxDashboardMiddleware:
    return HttpxDashboardMiddleware(
        url=settings.TASKIQ_DASHBOARD_URL,
        api_token=settings.TASKIQ_DASHBOARD_API_TOKEN,
        broker_name="app_worker",
    )