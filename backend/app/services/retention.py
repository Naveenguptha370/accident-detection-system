"""Identify expired evidence and video records based on retention cutoff."""

from datetime import datetime, timedelta, timezone


def cutoff_timestamp(retention_days: int) -> datetime:
    return datetime.now(timezone.utc) - timedelta(days=max(1, retention_days))
