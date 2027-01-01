"""Escalation timeout thresholds by incident severity."""

ACK_TIMEOUT_MINUTES = {"critical": 2, "high": 5, "medium": 10, "low": 20}


def timeout_minutes_for(severity: str) -> int:
    return ACK_TIMEOUT_MINUTES.get(severity.lower(), 10)
