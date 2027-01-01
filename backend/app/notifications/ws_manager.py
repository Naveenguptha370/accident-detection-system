"""Real-time WebSocket connection manager for monitoring, alerts, and incident updates."""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, Set

from fastapi import WebSocket

from app.core.logging_config import get_logger

logger = get_logger(__name__)


class ConnectionManager:
    """Manages channel-scoped WebSocket connections."""

    def __init__(self) -> None:
        self._channels: Dict[str, Set[WebSocket]] = defaultdict(set)

    async def connect(self, channel: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._channels[channel].add(websocket)
        logger.info("WebSocket connected on channel '%s' (active=%d)", channel, len(self._channels[channel]))

    def disconnect(self, channel: str, websocket: WebSocket) -> None:
        self._channels[channel].discard(websocket)

    async def broadcast(self, channel: str, event_type: str, payload: Dict[str, Any]) -> int:
        """Broadcast a JSON event to all clients subscribed to a channel."""
        message = json.dumps(
            {
                "channel": channel,
                "type": event_type,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "data": payload,
            },
            default=str,
        )
        dead: list[WebSocket] = []
        sent = 0
        for ws in list(self._channels[channel]):
            try:
                await ws.send_text(message)
                sent += 1
            except Exception:
                dead.append(ws)
        for ws in dead:
            self._channels[channel].discard(ws)
        return sent

    def active_count(self, channel: str) -> int:
        return len(self._channels[channel])


ws_manager = ConnectionManager()
