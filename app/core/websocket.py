from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional, Tuple
from bson import ObjectId
from fastapi import Depends, Query, WebSocket, WebSocketDisconnect, status
from fastapi.encoders import jsonable_encoder
from motor.motor_asyncio import AsyncIOMotorDatabase
from starlette.websockets import WebSocketState

from app.core.database import get_db
from app.core.security import decode_jwt_token

logger = logging.getLogger("websocket_manager")


def encode_ws_payload(payload: Any) -> Any:
    """Safely converts payload (including MongoDB ObjectId and datetime) to JSON-serializable primitives."""
    return jsonable_encoder(payload, custom_encoder={ObjectId: str})


def safe_print(msg: str) -> None:
    """Prints message safely to stdout, replacing characters if console codec does not support UTF-8/emojis."""
    try:
        print(msg, flush=True)
    except (UnicodeEncodeError, Exception):
        try:
            print(msg.encode("ascii", errors="replace").decode("ascii"), flush=True)
        except Exception:
            pass


class ConnectionManager:
    def __init__(self):
        # Maps user_id -> List[WebSocket]
        self.user_connections: Dict[str, List[WebSocket]] = {}
        # Maps room_id -> List[WebSocket]
        self.room_connections: Dict[str, List[WebSocket]] = {}
        # Maps WebSocket -> other_user_id (tracking which 1-on-1 chat this socket is actively viewing)
        self.socket_active_chat: Dict[WebSocket, str] = {}
        # Maps user_id -> (other_user_id, last_active_utc) from recent REST message interactions
        self.user_rest_active_chat: Dict[str, Tuple[str, datetime]] = {}

    @property
    def total_connected_users(self) -> int:
        """Returns the number of unique users currently connected."""
        return len(self.user_connections)

    @property
    def total_active_sockets(self) -> int:
        """Returns total active WebSocket connections across all users."""
        return sum(len(sockets) for sockets in self.user_connections.values())

    def get_room_socket_count(self, room_id: str) -> int:
        """Returns the number of active sockets listening in a room."""
        return len(self.room_connections.get(room_id, []))

    def get_room_user_ids(self, room_id: str) -> List[str]:
        """Returns list of user IDs that have at least one socket in the given room."""
        room_sockets = set(self.room_connections.get(room_id, []))
        if not room_sockets:
            return []
        return [
            uid for uid, sockets in self.user_connections.items()
            if room_sockets.intersection(sockets)
        ]

    async def connect(self, websocket: WebSocket, user_id: str, room_id: Optional[str] = None) -> bool:
        client_state = getattr(websocket, "client_state", None)
        app_state = getattr(websocket, "application_state", None)

        if client_state == WebSocketState.DISCONNECTED or app_state == WebSocketState.DISCONNECTED:
            return False

        if app_state != WebSocketState.CONNECTED:
            try:
                await websocket.accept()
            except (RuntimeError, WebSocketDisconnect, Exception) as exc:
                logger.info(f"WebSocket client {user_id} disconnected before handshake completed: {exc}")
                return False

        if user_id not in self.user_connections:
            self.user_connections[user_id] = []
        if websocket not in self.user_connections[user_id]:
            self.user_connections[user_id].append(websocket)

        if room_id:
            if room_id not in self.room_connections:
                self.room_connections[room_id] = []
            if websocket not in self.room_connections[room_id]:
                self.room_connections[room_id].append(websocket)

        room_str = f" | Room: '{room_id}' (in room: {self.get_room_socket_count(room_id)})" if room_id else ""
        safe_print(f"[WS CONNECT] User: {user_id}{room_str} | Connected Users: {self.total_connected_users} | Total Active Sockets: {self.total_active_sockets}")
        logger.info(f"WebSocket connected: user_id={user_id}, room_id={room_id}, total_users={self.total_connected_users}")
        return True

    def disconnect(self, websocket: WebSocket, user_id: str, room_id: Optional[str] = None):
        removed = False
        uid_str = str(user_id)
        if uid_str in self.user_connections:
            if websocket in self.user_connections[uid_str]:
                self.user_connections[uid_str].remove(websocket)
                removed = True
            if not self.user_connections[uid_str]:
                del self.user_connections[uid_str]
                self.user_rest_active_chat.pop(uid_str, None)

        if websocket in self.socket_active_chat:
            del self.socket_active_chat[websocket]

        if room_id and room_id in self.room_connections:
            if websocket in self.room_connections[room_id]:
                self.room_connections[room_id].remove(websocket)
                removed = True
            if not self.room_connections[room_id]:
                del self.room_connections[room_id]

        if removed:
            room_str = f" | Room: '{room_id}' (left in room: {self.get_room_socket_count(room_id)})" if room_id else ""
            safe_print(f"[WS DISCONNECT] User: {user_id}{room_str} | Connected Users: {self.total_connected_users} | Total Active Sockets: {self.total_active_sockets}")
            logger.info(f"WebSocket disconnected: user_id={user_id}, room_id={room_id}, total_users={self.total_connected_users}")

    def is_user_connected(self, user_id: str) -> bool:
        """Checks if a user currently has at least one active WebSocket connection."""
        return bool(self.user_connections.get(str(user_id)))

    def get_connected_user_ids(self) -> List[str]:
        """Returns list of user IDs currently connected."""
        return list(self.user_connections.keys())

    def set_socket_active_chat(self, websocket: WebSocket, other_user_id: Optional[str]):
        """Sets or clears the other_user_id this websocket connection is actively chatting with."""
        if other_user_id:
            self.socket_active_chat[websocket] = str(other_user_id)
        elif websocket in self.socket_active_chat:
            del self.socket_active_chat[websocket]

    def set_user_rest_active_chat(self, user_id: str, other_user_id: str):
        """Records that user_id recently opened/viewed messages with other_user_id via REST or WS."""
        if user_id and other_user_id:
            self.user_rest_active_chat[str(user_id)] = (str(other_user_id), datetime.now(timezone.utc))

    def clear_user_active_chat(self, user_id: str):
        """Clears active chat status for user_id across sockets and REST."""
        uid = str(user_id)
        self.user_rest_active_chat.pop(uid, None)
        user_sockets = self.user_connections.get(uid, [])
        for ws in user_sockets:
            if ws in self.socket_active_chat:
                del self.socket_active_chat[ws]

    def is_user_in_chat(self, user_id: str, other_user_id: str) -> bool:
        """
        Checks if `user_id` is currently actively inside a chat session with `other_user_id`.
        Returns True if:
        1. The user has an active WebSocket where socket_active_chat == other_user_id.
        2. OR the user is connected via WebSocket and recently (within 45s) viewed/read conversation with other_user_id.
        3. OR both users are in a shared chat room.
        Otherwise returns False.
        """
        uid = str(user_id)
        other_uid = str(other_user_id)

        if not self.is_user_connected(uid):
            return False

        # 1. Socket-level active chat check
        user_sockets = self.user_connections.get(uid, [])
        for ws in user_sockets:
            if self.socket_active_chat.get(ws) == other_uid:
                return True

        # 2. Check room-based chat if room connection was used
        chat_room_key_1 = f"chat_{uid}_{other_uid}"
        chat_room_key_2 = f"chat_{other_uid}_{uid}"
        for room_k in (chat_room_key_1, chat_room_key_2):
            if other_uid in self.get_room_user_ids(room_k) and uid in self.get_room_user_ids(room_k):
                return True

        # 3. Check recent REST/WS active window (within 45 seconds) while online
        if uid in self.user_rest_active_chat:
            last_other_uid, last_time = self.user_rest_active_chat[uid]
            if last_other_uid == other_uid:
                now = datetime.now(timezone.utc)
                if (now - last_time).total_seconds() <= 45:
                    return True

        return False

    async def send_personal_message(self, message: Dict[str, Any], user_id: str):
        """Sends a JSON message to all active sockets belonging to a user_id."""
        event_name = message.get("event", "unknown")
        if user_id in self.user_connections:
            socket_count = len(self.user_connections[user_id])
            safe_print(f"[WS EMIT] event='{event_name}' -> user={user_id} ({socket_count} socket(s))")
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
        else:
            safe_print(f"[WS EMIT SKIP] event='{event_name}' -> user={user_id} (not connected)")

    async def broadcast_to_room(self, message: Dict[str, Any], room_id: str, exclude_socket: Optional[WebSocket] = None):
        """Broadcasts a JSON message to all connected sockets in a specific room."""
        event_name = message.get("event", "unknown")
        if room_id in self.room_connections:
            socket_count = len(self.room_connections[room_id])
            safe_print(f"[WS BROADCAST] event='{event_name}' -> room='{room_id}' ({socket_count} socket(s))")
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
        else:
            print(f"📢 [WS BROADCAST SKIP] event='{event_name}' → room='{room_id}' (no listeners)")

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


async def safe_close_ws(websocket: WebSocket, code: int = status.WS_1008_POLICY_VIOLATION, reason: str = ""):
    """Safely closes a WebSocket without raising exceptions if already disconnected."""
    try:
        app_state = getattr(websocket, "application_state", None)
        client_state = getattr(websocket, "client_state", None)
        if client_state != WebSocketState.DISCONNECTED and app_state != WebSocketState.DISCONNECTED:
            await websocket.close(code=code, reason=reason)
    except Exception:
        pass


async def get_ws_user(
    websocket: WebSocket,
    token: Optional[str] = Query(None, description="JWT Access Token"),
    db: AsyncIOMotorDatabase = Depends(get_db),
) -> dict:
    """Authenticates a WebSocket connection using JWT query parameter token."""
    if not token:
        await safe_close_ws(websocket, code=status.WS_1008_POLICY_VIOLATION, reason="Missing authentication token")
        return None

    token = token.strip()
    if token.startswith("Bearer "):
        token = token[7:].strip()

    # Verify blacklisted token
    tokens_col = db["token_blacklist"]
    blacklisted = await tokens_col.find_one({"token": token})
    if blacklisted:
        await safe_close_ws(websocket, code=status.WS_1008_POLICY_VIOLATION, reason="Token has been revoked")
        return None

    try:
        payload = decode_jwt_token(token)
    except Exception:
        await safe_close_ws(websocket, code=status.WS_1008_POLICY_VIOLATION, reason="Invalid authentication token")
        return None

    if payload.get("type") != "access":
        await safe_close_ws(websocket, code=status.WS_1008_POLICY_VIOLATION, reason="Invalid token type")
        return None

    user_id = payload.get("sub")
    try:
        obj_id = ObjectId(user_id)
    except Exception:
        await safe_close_ws(websocket, code=status.WS_1008_POLICY_VIOLATION, reason="Invalid user ID in token")
        return None

    users_col = db["users"]
    user = await users_col.find_one({"_id": obj_id})

    if not user or not user.get("is_active", True):
        await safe_close_ws(websocket, code=status.WS_1008_POLICY_VIOLATION, reason="User not found or inactive")
        return None

    return user
