"""WebSocket endpoint for live dashboard updates."""

import asyncio
from typing import Dict, Set

import orjson
import redis.asyncio as aioredis
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.config import settings

router = APIRouter()


class ConnectionManager:
    """Manages WebSocket connections and broadcasts messages."""

    def __init__(self):
        self.active_connections: Dict[str, Set[WebSocket]] = {}

    async def connect(self, channel: str, websocket: WebSocket):
        """Accept a WebSocket connection and register it to a channel."""
        await websocket.accept()
        if channel not in self.active_connections:
            self.active_connections[channel] = set()
        self.active_connections[channel].add(websocket)

    def disconnect(self, channel: str, websocket: WebSocket):
        """Remove a WebSocket connection from a channel."""
        if channel in self.active_connections:
            self.active_connections[channel].discard(websocket)

    async def broadcast(self, channel: str, message: dict):
        """Broadcast a message to all connections on a channel."""
        if channel not in self.active_connections:
            return

        data = orjson.dumps(message).decode()
        disconnected = []
        for connection in self.active_connections[channel]:
            try:
                await connection.send_text(data)
            except Exception:
                disconnected.append(connection)
        for dead in disconnected:
            self.active_connections[channel].discard(dead)

    @property
    def connection_count(self) -> int:
        """Total number of active WebSocket connections."""
        return sum(len(conns) for conns in self.active_connections.values())


# Global connection manager
manager = ConnectionManager()


@router.websocket("/ws/live")
async def websocket_live(websocket: WebSocket):
    """
    WebSocket endpoint for live compliance events.

    Clients connect here to receive real-time violation alerts
    and event stream updates. Messages are pushed via Redis Pub/Sub.
    """
    channel = settings.WS_BROADCAST_CHANNEL
    await manager.connect(channel, websocket)

    # Subscribe to Redis Pub/Sub for violations
    redis = websocket.app.state.redis
    pubsub = redis.pubsub()
    await pubsub.subscribe(channel)

    try:
        # Send connection confirmation
        await websocket.send_text(
            orjson.dumps(
                {
                    "type": "connected",
                    "message": "Connected to DPDP Privacy Sentinel live feed",
                }
            ).decode()
        )

        # Listen for Redis Pub/Sub messages and forward to WebSocket
        while True:
            message = await pubsub.get_message(
                ignore_subscribe_messages=True, timeout=1.0
            )
            if message and message["type"] == "message":
                try:
                    data = orjson.loads(message["data"])
                    await websocket.send_text(
                        orjson.dumps({"type": "violation", "data": data}).decode()
                    )
                except Exception:
                    pass

            # Also check for incoming client messages (ping/pong, close)
            try:
                client_msg = await asyncio.wait_for(
                    websocket.receive_text(), timeout=0.1
                )
                if client_msg == "ping":
                    await websocket.send_text(
                        orjson.dumps({"type": "pong"}).decode()
                    )
            except asyncio.TimeoutError:
                pass

    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(channel, websocket)
        await pubsub.unsubscribe(channel)
        await pubsub.aclose()
