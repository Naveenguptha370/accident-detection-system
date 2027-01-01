"""Exponential backoff timing helper for interrupted RTSP streams."""


def compute_backoff_seconds(attempt: int, base: float = 1.0, cap: float = 30.0) -> float:
    return min(cap, base * (2 ** max(0, attempt)))
