import logging
from typing import Any, Dict, List, Optional
from bson import ObjectId
from fastapi import Depends, Query, WebSocket, WebSocketDisconnect, status
from fastapi.encoders import jsonable_encoder
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import get_db
from app.core.security import decode_jwt_token

logger = logging.getLogger("websocket_manager")


def encode_ws_payload(payload: Any) -> Any:
    """Safely converts payload (including MongoDB ObjectId and datetime) to JSON-serializable primitives."""
    return jsonable_encoder(payload, custom_encoder={ObjectId: str})


class ConnectionManager:
    def __init__(self):
        # Maps user_id -> List[WebSocket]
        self.user_connections: Dict[str, List[WebSocket]] = {}
        # Maps room_id -> List[WebSocket]
        self.room_connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, user_id: str, room_id: Optional[str] = None):
        await websocket.accept()
        if user_id not in self.user_connections:
            self.user_connections[user_id] = []
        self.user_connections[user_id].append(websocket)

        if room_id:
            if room_id not in self.room_connections:
                self.room_connections[room_id] = []
            self.room_connections[room_id].append(websocket)

        logger.info(f"WebSocket connected: user_id={user_id}, room_id={room_id}")

    def disconnect(self, websocket: WebSocket, user_id: str, room_id: Optional[str] = None):
        if user_id in self.user_connections:
            if websocket in self.user_connections[user_id]:
                self.user_connections[user_id].remove(websocket)
            if not self.user_connections[user_id]:
                del self.user_connections[user_id]

        if room_id and room_id in self.room_connections:
            if websocket in self.room_connections[room_id]:
                self.room_connections[room_id].remove(websocket)
            if not self.room_connections[room_id]:
                del self.room_connections[room_id]

        logger.info(f"WebSocket disconnected: user_id={user_id}, room_id={room_id}")

    def is_user_connected(self, user_id: str) -> bool:
        """Checks if a user currently has at least one active WebSocket connection."""
        return bool(self.user_connections.get(str(user_id)))

    def get_connected_user_ids(self) -> List[str]:
        """Returns list of user IDs currently connected."""
        return list(self.user_connections.keys())

    async def send_personal_message(self, message: Dict[str, Any], user_id: str):
        """Sends a JSON message to all active sockets belonging to a user_id."""
        if user_id in self.user_connections:
            encoded_payload = encode_ws_payload(message)
            dead_sockets = []
            for connection in self.user_connections[user_id]:
                try:
                    await connection.send_json(encoded_payload)
                except Exception as e:
                    logger.warning(f"Failed to send WS message to user {user_id}: {e}")
                    dead_sockets.append(connection)
            for dead in dead_sockets:
                self.disconnect(dead, user_id)

    async def broadcast_to_room(self, message: Dict[str, Any], room_id: str, exclude_socket: Optional[WebSocket] = None):
        """Broadcasts a JSON message to all connected sockets in a specific room."""
        if room_id in self.room_connections:
            encoded_payload = encode_ws_payload(message)
            dead_sockets = []
            for connection in self.room_connections[room_id]:
                if connection == exclude_socket:
                    continue
                try:
                    await connection.send_json(encoded_payload)
                except Exception as e:
                    logger.warning(f"Failed to broadcast WS to room {room_id}: {e}")
                    dead_sockets.append(connection)
            for dead in dead_sockets:
                if room_id in self.room_connections and dead in self.room_connections[room_id]:
                    self.room_connections[room_id].remove(dead)

    async def broadcast_global(self, message: Dict[str, Any], exclude_socket: Optional[WebSocket] = None):
        """Broadcasts a JSON message to all connected sockets across all rooms."""
        encoded_payload = encode_ws_payload(message)
        all_sockets = set()
        for user_sockets in self.user_connections.values():
            all_sockets.update(user_sockets)
        for room_sockets in self.room_connections.values():
            all_sockets.update(room_sockets)

        for connection in all_sockets:
            if connection == exclude_socket:
                continue
            try:
                await connection.send_json(encoded_payload)
            except Exception:
                pass


# Global connection manager instance
ws_manager = ConnectionManager()


async def get_ws_user(
    websocket: WebSocket,
    token: Optional[str] = Query(None, description="JWT Access Token"),
    db: AsyncIOMotorDatabase = Depends(get_db),
) -> dict:
    """Authenticates a WebSocket connection using JWT query parameter token."""
    if not token:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Missing authentication token")
        return None

    token = token.strip()
    if token.startswith("Bearer "):
        token = token[7:].strip()

    # Verify blacklisted token
    tokens_col = db["token_blacklist"]
    blacklisted = await tokens_col.find_one({"token": token})
    if blacklisted:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Token has been revoked")
        return None

    try:
        payload = decode_jwt_token(token)
    except Exception:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Invalid authentication token")
        return None

    if payload.get("type") != "access":
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Invalid token type")
        return None

    user_id = payload.get("sub")
    try:
        obj_id = ObjectId(user_id)
    except Exception:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Invalid user ID in token")
        return None

    users_col = db["users"]
    user = await users_col.find_one({"_id": obj_id})

    if not user or not user.get("is_active", True):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="User not found or inactive")
        return None

    return user
