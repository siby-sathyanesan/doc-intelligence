"""Taskiq broker. Handlers import this module; it does not import handlers."""

from typing import Any

from taskiq import SmartRetryMiddleware
from taskiq_redis import RedisAsyncResultBackend, RedisStreamBroker

from app.core.config import settings
from app.tasks.dashboard_middleware import dashboard_middleware
from app.tasks.exceptions import RetryableError

result_backend: RedisAsyncResultBackend[Any] = RedisAsyncResultBackend(
    redis_url=settings.TASKIQ_REDIS_URL,
    result_ex_time=settings.TASKIQ_RESULT_TTL,
)

broker = (
    RedisStreamBroker(
        url=settings.TASKIQ_REDIS_URL,
        queue_name=settings.TASKIQ_QUEUE_NAME,
        consumer_group_name=settings.TASKIQ_CONSUMER_GROUP,
        maxlen=settings.TASKIQ_STREAM_MAXLEN,
        idle_timeout=settings.TASKIQ_IDLE_TIMEOUT,
        xread_count=100,
        mkstream=True,
    )
    .with_result_backend(result_backend)
    .with_middlewares(
        dashboard_middleware(),
        SmartRetryMiddleware(
            default_retry_count=3,
            default_delay=10,
            use_jitter=True,
            use_delay_exponent=True,
            max_delay_exponent=300,
            types_of_exceptions=(RetryableError,),
        ),
    )
)
