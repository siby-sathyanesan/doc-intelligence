"""Retryable task failures. Anything else is not retried."""


class RetryableError(Exception):
    """Transport or storage failure that should be queued again."""
