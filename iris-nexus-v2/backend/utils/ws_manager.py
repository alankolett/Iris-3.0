"""
IRIS NEXUS 2.0 — WebSocket Manager (Phase 5)
Handles multiple connections, message queuing, and graceful disconnect.
"""
import asyncio
import json
import time
from fastapi import WebSocket


class WebSocketManager:
    def __init__(self):
        self._clients: list[WebSocket] = []
        self._lock = asyncio.Lock()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        async with self._lock:
            self._clients.append(ws)
        print(f"🔌 WS connected  — {len(self._clients)} client(s)")

    def disconnect(self, ws: WebSocket) -> None:
        try:
            self._clients.remove(ws)
        except ValueError:
            pass
        print(f"🔌 WS disconnected — {len(self._clients)} client(s)")

    async def broadcast(self, payload: dict) -> None:
        """Send to ALL connected clients. Dead connections are pruned."""
        if not self._clients:
            return

        # stamp every outgoing message
        payload.setdefault("ts", int(time.time() * 1000))
        message = json.dumps(payload)

        dead: list[WebSocket] = []
        async with self._lock:
            clients_snapshot = list(self._clients)

        for ws in clients_snapshot:
            try:
                await ws.send_text(message)
            except Exception:
                dead.append(ws)

        if dead:
            async with self._lock:
                for ws in dead:
                    try:
                        self._clients.remove(ws)
                    except ValueError:
                        pass

    async def send_to(self, ws: WebSocket, payload: dict) -> None:
        """Send to a specific client only."""
        payload.setdefault("ts", int(time.time() * 1000))
        try:
            await ws.send_text(json.dumps(payload))
        except Exception:
            self.disconnect(ws)

    @property
    def connection_count(self) -> int:
        return len(self._clients)
