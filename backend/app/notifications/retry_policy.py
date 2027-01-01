"""Retry configuration for transient SMTP/SMS failures."""

MAX_RETRIES = 3


def should_retry(attempt: int, status: str) -> bool:
    return status == "failed" and attempt < MAX_RETRIES
