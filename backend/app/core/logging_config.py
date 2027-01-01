"""Structured logging with automatic RTSP credential redaction."""

from __future__ import annotations

import logging
import sys

from app.core.security import mask_rtsp_credentials


class RedactingFormatter(logging.Formatter):
    """Logging formatter that redacts RTSP credentials from log records."""

    def format(self, record: logging.LogRecord) -> str:
        formatted = super().format(record)
        return mask_rtsp_credentials(formatted)


def configure_logging(level: str = "INFO") -> None:
    """Configure root logger for structured, credential-safe output."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        RedactingFormatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%S",
        )
    )
    root = logging.getLogger()
    root.setLevel(level.upper())
    root.handlers.clear()
    root.addHandler(handler)


def get_logger(name: str) -> logging.Logger:
    """Return a module-scoped logger."""
    return logging.getLogger(name)
