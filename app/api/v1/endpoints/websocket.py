import json
import logging
from typing import Optional
from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import get_db
from app.core.websocket import encode_ws_payload, get_ws_user, ws_manager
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
        from app.services.unread_realtime_service import unread_realtime_service

        # Notify user connected
        await websocket.send_json(encode_ws_payload({
            "event": "connected",
            "user_id": user_id,
            "message": "Connected to chat real-time WebSocket.",
        }))

        # Stream current unread counts immediately on connect
        await unread_realtime_service.push_unread_messages_count(db, user_id)
        await unread_realtime_service.push_unread_notifications_count(db, user_id)

        while True:
            raw_msg = await websocket.receive_text()
            if raw_msg.strip() == "ping":
                await websocket.send_text("pong")
                continue

            try:
                data = json.loads(raw_msg)
            except Exception:
                await websocket.send_json(encode_ws_payload({"event": "error", "detail": "Invalid JSON format."}))
                continue

            event_type = str(data.get("type") or data.get("event") or "").strip().lower()

            if event_type == "chat_message":
                recipient_id = data.get("recipient_id")
                content = data.get("content")

                if not recipient_id or not content:
                    await websocket.send_json(encode_ws_payload({"event": "error", "detail": "recipient_id and content required."}))
                    continue

                try:
                    # Save message to DB via service (which automatically notifies recipient and updates unread counts)
                    res = await message_service.send_message(
                        db=db,
                        sender=user,
                        recipient_id=recipient_id,
                        content=content,
                        file=None,
                    )
                    # Confirm to sender
                    await websocket.send_json(encode_ws_payload({"event": "message_sent", "message": res}))
                except Exception as e:
                    await websocket.send_json(encode_ws_payload({"event": "error", "detail": str(e)}))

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
                    await message_service.mark_conversation_seen(db=db, user=user, other_user_id=other_user_id)

            elif event_type in ["get_unread_messages_count", "get_messages_count"]:
                await unread_realtime_service.push_unread_messages_count(db, user_id)

            elif event_type in ["get_unread_notifications_count", "get_notifications_count"]:
                await unread_realtime_service.push_unread_notifications_count(db, user_id)

            elif event_type in ["get_unread_counts", "sync_counts"]:
                await unread_realtime_service.push_all_unread_counts(db, user_id)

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
    WebSocket endpoint for real-time in-app notification streaming and live badge counters.
    
    Connect:
        ws://<host>:<port>/api/v1/ws/notifications?token=YOUR_JWT_ACCESS_TOKEN
    """
    user = await get_ws_user(websocket, token=token, db=db)
    if not user:
        return

    user_id = str(user["_id"])
    await ws_manager.connect(websocket, user_id=user_id)

    try:
        from app.services.unread_realtime_service import unread_realtime_service

        await websocket.send_json(encode_ws_payload({
            "event": "connected",
            "user_id": user_id,
            "message": "Connected to notifications real-time WebSocket.",
        }))

        # Stream current unread counters immediately upon connection
        await unread_realtime_service.push_unread_notifications_count(db, user_id)
        await unread_realtime_service.push_unread_messages_count(db, user_id)

        while True:
            raw_msg = await websocket.receive_text()
            if raw_msg.strip() == "ping":
                await websocket.send_text("pong")
                continue

            try:
                data = json.loads(raw_msg)
            except Exception:
                continue

            event_type = str(data.get("type") or data.get("event") or "").strip().lower()

            if event_type in ["get_unread_notifications_count", "get_notifications_count"]:
                await unread_realtime_service.push_unread_notifications_count(db, user_id)
            elif event_type in ["get_unread_messages_count", "get_messages_count"]:
                await unread_realtime_service.push_unread_messages_count(db, user_id)
            elif event_type in ["get_unread_counts", "sync_counts"]:
                await unread_realtime_service.push_all_unread_counts(db, user_id)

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
        await websocket.send_json(encode_ws_payload({
            "event": "connected",
            "room_id": room_id,
            "trip_id": trip_id,
            "message": f"Connected to trip room: {trip_id}",
        }))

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
    print(f"[Map Socket] Connected: user={user_id} joined room 'map_pins'")

    try:
        await websocket.send_json(encode_ws_payload({
            "event": "connected",
            "room_id": room_id,
            "message": "Connected to real-time map pins room. Send {'type': 'location_update', 'latitude': float, 'longitude': float} to update your GPS live position.",
        }))

        import json
        from app.services.proximity_service import proximity_service

        while True:
            raw_msg = await websocket.receive_text()
            if raw_msg == "ping":
                await websocket.send_text("pong")
                print(f"[Map Socket] Heartbeat: ping/pong from user={user_id}")
                continue

            try:
                data = json.loads(raw_msg)
            except Exception:
                continue

            event_type = str(data.get("type") or data.get("event") or "").strip().lower()

            if event_type == "location_update":
                lat = data.get("latitude")
                lng = data.get("longitude")
                if lat is not None and lng is not None:
                    try:
                        lat_f = float(lat)
                        lng_f = float(lng)
                        speed = float(data.get("speed_mph")) if data.get("speed_mph") is not None else None
                        heading = float(data.get("heading_degrees")) if data.get("heading_degrees") is not None else None
                        accuracy = float(data.get("accuracy_meters")) if data.get("accuracy_meters") is not None else None
                        print(f"[Map Socket] Received 'location_update' from user={user_id} | lat={lat_f:.6f}, lng={lng_f:.6f}, speed={speed}, heading={heading}")

                        res = await proximity_service.update_user_location(
                            db=db,
                            user_id=user_id,
                            latitude=lat_f,
                            longitude=lng_f,
                            speed_mph=speed,
                            heading_degrees=heading,
                            accuracy_meters=accuracy,
                        )
                        await websocket.send_json(encode_ws_payload({
                            "event": "location_updated",
                            "latitude": lat_f,
                            "longitude": lng_f,
                            "updated_at": res["updated_at"].isoformat() if hasattr(res["updated_at"], "isoformat") else str(res["updated_at"]),
                        }))
                        print(f"[Map Socket] Emitted 'location_updated' to user={user_id}")
                    except Exception as loc_err:
                        print(f"[Map Socket] Error: 'location_update' failed for user={user_id} | {loc_err}")
                        await websocket.send_json(encode_ws_payload({"event": "error", "detail": f"Failed to record location: {str(loc_err)}"}))
                else:
                    print(f"[Map Socket] Warning: 'location_update' missing coordinates from user={user_id}")
                    await websocket.send_json(encode_ws_payload({"event": "error", "detail": "latitude and longitude required for location_update."}))

    except WebSocketDisconnect:
        print(f"[Map Socket] Disconnected: user={user_id} left room 'map_pins'")
        ws_manager.disconnect(websocket, user_id=user_id, room_id=room_id)
    except Exception as e:
        print(f"[Map Socket] Error: unexpected failure for user={user_id} | {e}")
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
        await websocket.send_json(encode_ws_payload({
            "event": "connected",
            "room_id": room_id,
            "message": "Connected to real-time admin notifications room.",
        }))

        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")

    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, user_id=user_id, room_id=room_id)
    except Exception as e:
        logger.error(f"Admin Notifications WS error: {e}")
        ws_manager.disconnect(websocket, user_id=user_id, room_id=room_id)
