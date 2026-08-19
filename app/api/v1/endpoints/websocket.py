import logging
from typing import Optional
from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import get_db
from app.core.websocket import get_ws_user, ws_manager
from app.services.message_service import message_service

logger = logging.getLogger("websocket_endpoints")

user_router = APIRouter(prefix="/ws", tags=["WebSocket Real-Time"])
admin_router = APIRouter(prefix="/ws", tags=["WebSocket Real-Time"])
router = APIRouter(prefix="/ws", tags=["WebSocket Real-Time"])


# --- User WebSocket Endpoints ---

@user_router.websocket("/chat")
@router.websocket("/chat")
async def websocket_chat(
    websocket: WebSocket,
    token: Optional[str] = Query(None, description="JWT Access Token"),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    """
    WebSocket endpoint for real-time 1-on-1 direct messaging, typing indicators, and read receipts.
    
    Connect:
        ws://<host>:<port>/api/v1/ws/chat?token=YOUR_JWT_ACCESS_TOKEN
    """
    user = await get_ws_user(websocket, token=token, db=db)
    if not user:
        return

    user_id = str(user["_id"])
    await ws_manager.connect(websocket, user_id=user_id)

    try:
        # Notify user connected
        await websocket.send_json({
            "event": "connected",
            "user_id": user_id,
            "message": "Connected to chat real-time WebSocket.",
        })

        while True:
            data = await websocket.receive_json()
            event_type = data.get("type")

            if event_type == "chat_message":
                recipient_id = data.get("recipient_id")
                content = data.get("content")

                if not recipient_id or not content:
                    await websocket.send_json({"event": "error", "detail": "recipient_id and content required."})
                    continue

                try:
                    # Save message to DB via service
                    res = await message_service.send_message(
                        db=db,
                        sender=user,
                        recipient_id=recipient_id,
                        content=content,
                        file=None,
                    )
                    payload = {
                        "event": "new_message",
                        "message": res,
                    }
                    # Send to recipient via WebSocket if online
                    await ws_manager.send_personal_message(payload, recipient_id)
                    # Confirm to sender
                    await websocket.send_json({"event": "message_sent", "message": res})
                except Exception as e:
                    await websocket.send_json({"event": "error", "detail": str(e)})

            elif event_type == "typing":
                recipient_id = data.get("recipient_id")
                is_typing = bool(data.get("is_typing", False))
                if recipient_id:
                    await ws_manager.send_personal_message(
                        {
                            "event": "typing_status",
                            "sender_id": user_id,
                            "is_typing": is_typing,
                        },
                        recipient_id,
                    )

            elif event_type == "read":
                other_user_id = data.get("other_user_id")
                if other_user_id:
                    await ws_manager.send_personal_message(
                        {
                            "event": "conversation_read",
                            "read_by_user_id": user_id,
                        },
                        other_user_id,
                    )

    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, user_id=user_id)
    except Exception as e:
        logger.error(f"Chat WS error: {e}")
        ws_manager.disconnect(websocket, user_id=user_id)


@user_router.websocket("/notifications")
@router.websocket("/notifications")
async def websocket_notifications(
    websocket: WebSocket,
    token: Optional[str] = Query(None, description="JWT Access Token"),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    """
    WebSocket endpoint for real-time in-app notification streaming.
    
    Connect:
        ws://<host>:<port>/api/v1/ws/notifications?token=YOUR_JWT_ACCESS_TOKEN
    """
    user = await get_ws_user(websocket, token=token, db=db)
    if not user:
        return

    user_id = str(user["_id"])
    await ws_manager.connect(websocket, user_id=user_id)

    try:
        await websocket.send_json({
            "event": "connected",
            "user_id": user_id,
            "message": "Connected to notifications real-time WebSocket.",
        })

        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")

    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, user_id=user_id)
    except Exception as e:
        logger.error(f"Notifications WS error: {e}")
        ws_manager.disconnect(websocket, user_id=user_id)


@user_router.websocket("/trips/{trip_id}")
@router.websocket("/trips/{trip_id}")
async def websocket_trip_room(
    websocket: WebSocket,
    trip_id: str,
    token: Optional[str] = Query(None, description="JWT Access Token"),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    """
    WebSocket room endpoint for live trip updates.
    
    Connect:
        ws://<host>:<port>/api/v1/ws/trips/{trip_id}?token=YOUR_JWT_ACCESS_TOKEN
    """
    user = await get_ws_user(websocket, token=token, db=db)
    if not user:
        return

    user_id = str(user["_id"])
    room_id = f"trip_{trip_id}"
    await ws_manager.connect(websocket, user_id=user_id, room_id=room_id)

    try:
        await websocket.send_json({
            "event": "connected",
            "room_id": room_id,
            "trip_id": trip_id,
            "message": f"Connected to trip room: {trip_id}",
        })

        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")

    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, user_id=user_id, room_id=room_id)
    except Exception as e:
        logger.error(f"Trip WS error: {e}")
        ws_manager.disconnect(websocket, user_id=user_id, room_id=room_id)


@user_router.websocket("/maps/pins")
@router.websocket("/maps/pins")
async def websocket_map_pins(
    websocket: WebSocket,
    token: Optional[str] = Query(None, description="JWT Access Token"),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    """
    WebSocket endpoint for real-time live map pin broadcasts (community fishing spot reports).
    
    Connect:
        ws://<host>:<port>/api/v1/ws/maps/pins?token=YOUR_JWT_ACCESS_TOKEN
    """
    user = await get_ws_user(websocket, token=token, db=db)
    if not user:
        return

    user_id = str(user["_id"])
    room_id = "map_pins"
    await ws_manager.connect(websocket, user_id=user_id, room_id=room_id)

    try:
        await websocket.send_json({
            "event": "connected",
            "room_id": room_id,
            "message": "Connected to real-time map pins room.",
        })

        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")

    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, user_id=user_id, room_id=room_id)
    except Exception as e:
        logger.error(f"Map Pins WS error: {e}")
        ws_manager.disconnect(websocket, user_id=user_id, room_id=room_id)


# --- Admin WebSocket Endpoints ---

@admin_router.websocket("/admin/notifications")
@router.websocket("/admin/notifications")
async def websocket_admin_notifications(
    websocket: WebSocket,
    token: Optional[str] = Query(None, description="Admin JWT Access Token"),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    """
    WebSocket endpoint for real-time streaming of admin notifications (system alerts, new verifications, etc.).
    
    Connect:
        ws://<host>:<port>/api/v1/ws/admin/notifications?token=YOUR_ADMIN_JWT_ACCESS_TOKEN
    """
    user = await get_ws_user(websocket, token=token, db=db)
    if not user:
        return

    if str(user.get("role", "")).lower() != "admin":
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Admin privileges required")
        return

    user_id = str(user["_id"])
    room_id = "admin_notifications"
    await ws_manager.connect(websocket, user_id=user_id, room_id=room_id)

    try:
        await websocket.send_json({
            "event": "connected",
            "room_id": room_id,
            "message": "Connected to real-time admin notifications room.",
        })

        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")

    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, user_id=user_id, room_id=room_id)
    except Exception as e:
        logger.error(f"Admin Notifications WS error: {e}")
        ws_manager.disconnect(websocket, user_id=user_id, room_id=room_id)
