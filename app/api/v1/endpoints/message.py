from typing import Optional
from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.api.v1.endpoints.auth import get_current_user
from app.schemas.auth import MessageResponse as AuthMessageResponse
from app.schemas.message import (
    ConversationListResponse,
    MessageListResponse,
    MessageResponse,
    UserSearchListResponse,
)
from app.services.message_service import message_service
from app.services.trip_datetime_service import resolve_timezone_name

router = APIRouter(prefix="/messages", tags=["User Messaging Flow"])


def _extract_viewer_timezone(request: Request, timezone_param: Optional[str], user: dict) -> str:
    raw_tz = (
        timezone_param
        or (request.headers.get("X-Timezone") if hasattr(request, "headers") else None)
        or (request.headers.get("Timezone") if hasattr(request, "headers") else None)
        or getattr(request.state, "timezone", None)
        or user.get("timezone", "UTC")
    )
    return resolve_timezone_name(raw_tz)


@router.get(
    "/users/search",
    response_model=UserSearchListResponse,
    summary="Search Users to Chat",
    description="Search other users by full_name or username to initiate a private chat conversation.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def search_users(
    request: Request,
    q: Optional[str] = Query(None, description="Search term for full_name or username"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Items per page"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    timezone: Optional[str] = Query(None, description="Client IANA timezone (e.g. 'Asia/Dhaka', 'America/New_York', 'UTC')"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    viewer_tz = _extract_viewer_timezone(request, timezone, current_user)
    result = await message_service.search_users(
        db=db,
        current_user=current_user,
        query=q,
        page=page,
        size=size,
        offset=offset,
        viewer_tz=viewer_tz,
    )
    return UserSearchListResponse(**result)


@router.post(
    "",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Send Private Message",
    description="Send a text or photo message to another user. Uploaded images are automatically processed and resized to max 1080px resolution.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def send_message(
    request: Request,
    recipient_id: str = Form(..., description="Target user ID to receive the message"),
    content: Optional[str] = Form(None, description="Optional message text content"),
    file: Optional[UploadFile] = File(None, description="Optional image file (auto resized to max 1080px)"),
    timezone: Optional[str] = Query(None, description="Client IANA timezone (e.g. 'Asia/Dhaka', 'America/New_York', 'UTC')"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    viewer_tz = _extract_viewer_timezone(request, timezone, current_user)
    result = await message_service.send_message(
        db=db,
        sender=current_user,
        recipient_id=recipient_id,
        content=content,
        file=file,
        viewer_tz=viewer_tz,
    )
    return MessageResponse(**result)


@router.get(
    "/conversations",
    response_model=ConversationListResponse,
    summary="Get Conversations List",
    description="Retrieve paginated list of active conversations with unread_count, last_message summary, and recipient online/last_seen status.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_conversations(
    request: Request,
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Items per page"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    timezone: Optional[str] = Query(None, description="Client IANA timezone (e.g. 'Asia/Dhaka', 'America/New_York', 'UTC')"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    viewer_tz = _extract_viewer_timezone(request, timezone, current_user)
    result = await message_service.get_conversations(
        db=db,
        user=current_user,
        page=page,
        size=size,
        offset=offset,
        viewer_tz=viewer_tz,
    )
    return ConversationListResponse(**result)


@router.get(
    "/conversations/{other_user_id}",
    response_model=MessageListResponse,
    summary="Get Conversation Messages",
    description="Retrieve paginated message history with a specific user. Automatically marks unread incoming messages as seen.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_messages(
    request: Request,
    other_user_id: str,
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Items per page"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    timezone: Optional[str] = Query(None, description="Client IANA timezone (e.g. 'Asia/Dhaka', 'America/New_York', 'UTC')"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    viewer_tz = _extract_viewer_timezone(request, timezone, current_user)
    result = await message_service.get_messages(
        db=db,
        user=current_user,
        other_user_id=other_user_id,
        page=page,
        size=size,
        offset=offset,
        viewer_tz=viewer_tz,
    )
    return MessageListResponse(**result)



@router.put(
    "/conversations/{other_user_id}/read",
    response_model=AuthMessageResponse,
    summary="Mark Conversation as Seen",
    description="Mark all incoming messages in a conversation as seen.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def mark_conversation_seen(
    request: Request,
    other_user_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await message_service.mark_conversation_seen(
        db=db,
        user=current_user,
        other_user_id=other_user_id,
    )
    return AuthMessageResponse(message=result["message"])


@router.delete(
    "/conversations/{other_user_id}",
    response_model=AuthMessageResponse,
    summary="Delete Conversation",
    description="Delete an entire chat conversation history for the current user.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def delete_conversation(
    request: Request,
    other_user_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await message_service.delete_conversation(
        db=db,
        user=current_user,
        other_user_id=other_user_id,
    )
    return AuthMessageResponse(message=result["message"])


@router.delete(
    "/{message_id}",
    response_model=AuthMessageResponse,
    summary="Delete Single Message",
    description="Delete a specific message from chat history for the current user.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def delete_message(
    request: Request,
    message_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await message_service.delete_message(
        db=db,
        user=current_user,
        message_id=message_id,
    )
    return AuthMessageResponse(message=result["message"])


@router.post(
    "/presence/ping",
    summary="Ping Active Presence",
    description="Heartbeat endpoint to update user's online active status ('Active Now').",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def ping_presence(
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await message_service.ping_presence(db=db, user=current_user)
