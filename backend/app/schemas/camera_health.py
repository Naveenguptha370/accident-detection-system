"""Camera heartbeat telemetry schema."""

from datetime import datetime
from pydantic import BaseModel


class CameraHealthReport(BaseModel):
    camera_id: int
    reachable: bool
    latency_ms: float = 0.0
    checked_at: datetime
