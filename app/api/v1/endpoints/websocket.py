from datetime import datetime, timezone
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
    other_user_id: Optional[str] = Query(None, description="Optional target user ID if entering a specific chat room"),
    recipient_id: Optional[str] = Query(None, description="Alias for other_user_id"),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    """
    WebSocket endpoint for real-time 1-on-1 direct messaging, typing indicators, and read receipts.
    
    Connect:
        ws://<host>:<port>/api/v1/ws/chat?token=YOUR_JWT_ACCESS_TOKEN
        Or (with active chat partner):
        ws://<host>:<port>/api/v1/ws/chat?token=YOUR_JWT_ACCESS_TOKEN&other_user_id=TARGET_USER_ID
    """
    user = await get_ws_user(websocket, token=token, db=db)
    if not user:
        return

    user_id = str(user["_id"])
    target_chat_user = str(other_user_id or recipient_id or "").strip() or None
    room_id = f"chat_{min(user_id, target_chat_user)}_{max(user_id, target_chat_user)}" if target_chat_user else None

    if not await ws_manager.connect(websocket, user_id=user_id, room_id=room_id):
        return

    if target_chat_user:
        ws_manager.set_socket_active_chat(websocket, target_chat_user)

    try:
        from app.services.unread_realtime_service import unread_realtime_service

        # Notify user connected and update presence
        await db["users"].update_one({"_id": user["_id"]}, {"$set": {"last_active_at": datetime.now(timezone.utc)}})
        await websocket.send_json(encode_ws_payload({
            "event": "connected",
            "user_id": user_id,
            "active_chat_user": target_chat_user,
            "message": "Connected to chat real-time WebSocket.",
        }))

        # Stream current unread counts immediately on connect
        await unread_realtime_service.push_unread_messages_count(db, user_id)
        await unread_realtime_service.push_unread_notifications_count(db, user_id)

        while True:
            raw_msg = await websocket.receive_text()
            if raw_msg.strip() == "ping":
                await db["users"].update_one({"_id": user["_id"]}, {"$set": {"last_active_at": datetime.now(timezone.utc)}})
                await websocket.send_text("pong")
                continue

            try:
                data = json.loads(raw_msg)
            except Exception:
                await websocket.send_json(encode_ws_payload({"event": "error", "detail": "Invalid JSON format."}))
                continue

            event_type = str(data.get("type") or data.get("event") or "").strip().lower()

            if event_type in ("join_chat", "enter_chat", "open_chat"):
                target = str(data.get("other_user_id") or data.get("recipient_id") or "").strip()
                if target:
                    ws_manager.set_socket_active_chat(websocket, target)
                    await websocket.send_json(encode_ws_payload({
                        "event": "chat_entered",
                        "other_user_id": target,
                    }))
                continue

            elif event_type in ("leave_chat", "close_chat", "exit_chat"):
                ws_manager.set_socket_active_chat(websocket, None)
                await websocket.send_json(encode_ws_payload({
                    "event": "chat_left",
                }))
                continue

            elif event_type == "chat_message":
                msg_recipient_id = data.get("recipient_id")
                content = data.get("content")

                if not msg_recipient_id or not content:
                    await websocket.send_json(encode_ws_payload({"event": "error", "detail": "recipient_id and content required."}))
                    continue

                ws_manager.set_socket_active_chat(websocket, msg_recipient_id)

                try:
                    # Save message to DB via service (which notifies recipient conditionally if not in chat)
                    res = await message_service.send_message(
                        db=db,
                        sender=user,
                        recipient_id=msg_recipient_id,
                        content=content,
                        file=None,
                    )
                    # Confirm to sender
                    await websocket.send_json(encode_ws_payload({"event": "message_sent", "message": res}))
                except Exception as e:
                    await websocket.send_json(encode_ws_payload({"event": "error", "detail": str(e)}))

            elif event_type == "typing":
                msg_recipient_id = data.get("recipient_id")
                is_typing = bool(data.get("is_typing", False))
                if msg_recipient_id:
                    ws_manager.set_socket_active_chat(websocket, msg_recipient_id)
                    await ws_manager.send_personal_message(
                        {
                            "event": "typing_status",
                            "sender_id": user_id,
                            "is_typing": is_typing,
                        },
                        msg_recipient_id,
                    )

            elif event_type == "read":
                other_uid = data.get("other_user_id")
                if other_uid:
                    ws_manager.set_socket_active_chat(websocket, other_uid)
                    await message_service.mark_conversation_seen(db=db, user=user, other_user_id=other_uid)

            elif event_type in ["get_unread_messages_count", "get_messages_count"]:
                await unread_realtime_service.push_unread_messages_count(db, user_id)

            elif event_type in ["get_unread_notifications_count", "get_notifications_count"]:
                await unread_realtime_service.push_unread_notifications_count(db, user_id)

            elif event_type in ["get_unread_counts", "sync_counts"]:
                await unread_realtime_service.push_all_unread_counts(db, user_id)

    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, user_id=user_id, room_id=room_id)
    except Exception as e:
        logger.error(f"Chat WS error: {e}")
        ws_manager.disconnect(websocket, user_id=user_id, room_id=room_id)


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
    if not await ws_manager.connect(websocket, user_id=user_id):
        return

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
    if not await ws_manager.connect(websocket, user_id=user_id, room_id=room_id):
        return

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
    if not await ws_manager.connect(websocket, user_id=user_id, room_id=room_id):
        return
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


@user_router.websocket("/tracks/{track_id}")
@router.websocket("/tracks/{track_id}")
async def websocket_track_stream(
    websocket: WebSocket,
    track_id: str,
    token: Optional[str] = Query(None, description="JWT Access Token"),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    """
    WebSocket endpoint for real-time GPS track recording and breadcrumb streaming.
    
    Connect:
        ws://<host>:<port>/api/v1/ws/tracks/{track_id}?token=YOUR_JWT_ACCESS_TOKEN
        
    Client messages:
        1. Heartbeat:
           "ping" -> responds "pong"
           
        2. Stream GPS Fix:
           {
               "type": "point",
               "latitude": 26.252633,
               "longitude": -80.070660,
               "speed_mph": 18.5,            // optional
               "heading_degrees": 45.0,      // optional
               "accuracy_meters": 3.5,       // optional
               "altitude_meters": 1.2        // optional
           }
           
           Responds with:
           {
               "event": "point_recorded",
               "track_id": track_id,
               "sequence": 1,
               "latitude": 26.252633,
               "longitude": -80.070660,
               "total_distance_miles": 0.0,
               "point_count": 1,
               "duration_seconds": 15,
               "formatted_duration": "15 sec"
           }
           
        3. Conclude Track:
           {
               "type": "stop",
               "title": "Finished trip",     // optional
               "notes": "Good run",          // optional
               "discard": false              // optional
           }
    """
    user = await get_ws_user(websocket, token=token, db=db)
    if not user:
        return

    user_id = str(user["_id"])
    from bson import ObjectId
    from app.services.track_service import TRACK_COLLECTION, track_service
    from app.models.track import TrackStatus

    try:
        track_obj_id = ObjectId(str(track_id))
    except Exception:
        try:
            await websocket.accept()
            await websocket.send_json(encode_ws_payload({"event": "error", "detail": f"Invalid track_id: '{track_id}'"}))
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        except Exception:
            pass
        return

    track = await db[TRACK_COLLECTION].find_one(
        {"_id": track_obj_id, "user_id": user_id},
        {"_id": 1, "title": 1, "status": 1, "point_count": 1},
    )
    if not track:
        try:
            await websocket.accept()
            await websocket.send_json(encode_ws_payload({"event": "error", "detail": f"Track '{track_id}' not found for this user."}))
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        except Exception:
            pass
        return

    room_id = f"track_{track_id}"
    if not await ws_manager.connect(websocket, user_id=user_id, room_id=room_id):
        return

    try:
        await websocket.send_json(encode_ws_payload({
            "event": "connected",
            "room_id": room_id,
            "track_id": track_id,
            "title": track.get("title"),
            "status": track.get("status"),
            "point_count": track.get("point_count", 0),
            "message": "Connected to GPS track recording stream. Send {'type': 'point', 'latitude': float, 'longitude': float}",
        }))

        import json

        while True:
            raw_msg = await websocket.receive_text()
            if raw_msg == "ping":
                await websocket.send_text("pong")
                continue

            try:
                data = json.loads(raw_msg)
            except Exception:
                await websocket.send_json(encode_ws_payload({"event": "error", "detail": "Invalid JSON format."}))
                continue

            msg_type = str(data.get("type") or data.get("event") or "").strip().lower()

            if msg_type in ("point", "location_update", "track_point"):
                lat = data.get("latitude")
                lng = data.get("longitude")
                if lat is None or lng is None:
                    await websocket.send_json(encode_ws_payload({"event": "error", "detail": "latitude and longitude required for point."}))
                    continue

                try:
                    lat_f = float(lat)
                    lng_f = float(lng)
                    speed = float(data.get("speed_mph")) if data.get("speed_mph") is not None else None
                    heading = float(data.get("heading_degrees")) if data.get("heading_degrees") is not None else None
                    accuracy = float(data.get("accuracy_meters")) if data.get("accuracy_meters") is not None else None
                    altitude = float(data.get("altitude_meters")) if data.get("altitude_meters") is not None else None

                    rec_result = await track_service.record_point(
                        db=db,
                        user_id=user_id,
                        track_id=track_id,
                        latitude=lat_f,
                        longitude=lng_f,
                        speed_mph=speed,
                        heading_degrees=heading,
                        accuracy_meters=accuracy,
                        altitude_meters=altitude,
                    )

                    await websocket.send_json(encode_ws_payload({
                        "event": "point_recorded",
                        "track_id": track_id,
                        "sequence": rec_result["sequence"],
                        "latitude": lat_f,
                        "longitude": lng_f,
                        "total_distance_miles": rec_result["total_distance_miles"],
                        "total_distance_nautical_miles": rec_result["total_distance_nautical_miles"],
                        "total_distance_km": rec_result["total_distance_km"],
                        "point_count": rec_result["point_count"],
                        "duration_seconds": rec_result["duration_seconds"],
                        "formatted_duration": rec_result["formatted_duration"],
                        "max_speed_mph": rec_result["max_speed_mph"],
                        "avg_speed_mph": rec_result["avg_speed_mph"],
                    }))
                except Exception as point_err:
                    logger.warning("Error recording track point via WS for user %s: %s", user_id, point_err)
                    await websocket.send_json(encode_ws_payload({"event": "error", "detail": str(point_err)}))

            elif msg_type == "pause":
                try:
                    res = await track_service.pause_track(db=db, user=user, track_id=track_id)
                    await websocket.send_json(encode_ws_payload({
                        "event": "track_paused",
                        "track_id": track_id,
                        "status": "paused",
                    }))
                except Exception as pause_err:
                    await websocket.send_json(encode_ws_payload({"event": "error", "detail": str(pause_err)}))

            elif msg_type == "resume":
                try:
                    res = await track_service.resume_track(db=db, user=user, track_id=track_id)
                    await websocket.send_json(encode_ws_payload({
                        "event": "track_resumed",
                        "track_id": track_id,
                        "status": "recording",
                    }))
                except Exception as resume_err:
                    await websocket.send_json(encode_ws_payload({"event": "error", "detail": str(resume_err)}))

            elif msg_type in ("stop", "finish"):
                title_upd = data.get("title")
                notes_upd = data.get("notes")
                discard_flag = bool(data.get("discard", False))
                try:
                    res = await track_service.stop_track(
                        db=db,
                        user=user,
                        track_id=track_id,
                        title=title_upd,
                        notes=notes_upd,
                        discard=discard_flag,
                    )
                    await websocket.send_json(encode_ws_payload({
                        "event": "track_stopped",
                        "track_id": track_id,
                        "status": res["status"],
                        "total_distance_miles": res["distance_miles"],
                        "duration_seconds": res["duration_seconds"],
                        "formatted_duration": res["formatted_duration"],
                        "point_count": res["point_count"],
                        "avg_speed_mph": res["avg_speed_mph"],
                    }))
                except Exception as stop_err:
                    await websocket.send_json(encode_ws_payload({"event": "error", "detail": str(stop_err)}))
                break

            else:
                await websocket.send_json(encode_ws_payload({
                    "event": "error",
                    "detail": f"Unknown event type '{msg_type}'. Expected 'point', 'pause', 'resume', or 'stop'.",
                }))

    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, user_id=user_id, room_id=room_id)
    except Exception as e:
        logger.error(f"Track WS error for user {user_id}: {e}")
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
    if not await ws_manager.connect(websocket, user_id=user_id, room_id=room_id):
        return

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
