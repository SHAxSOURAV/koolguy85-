from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


# --- User Search Schemas ---

class UserSearchItemResponse(BaseModel):
    user_id: str
    full_name: Optional[str] = None
    username: str
    profile_picture: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    is_online: bool = False
    last_seen: Optional[datetime] = None


class UserSearchListResponse(BaseModel):
    items: List[UserSearchItemResponse] = Field(default_factory=list)
    total: int = 0
    page: int = 1
    size: int = 20
    offset: int = 0
    has_more: bool = False


# --- Message & Conversation Schemas ---

class MessageResponse(BaseModel):
    id: str
    sender_id: str
    recipient_id: str
    content: Optional[str] = None
    image_url: Optional[str] = None
    status: str = "sent"  # "sent", "delivered", "seen"
    is_unread: bool = Field(default=True, description="Whether this message is unread (true if status != 'seen', false if seen)")
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": "6a6f105710a995a1425ad045",
                "sender_id": "6a6ee38837f2fb301327adf8",
                "recipient_id": "6a6ee9f965a42ceecb38f94f",
                "content": "Hey bro, nice catch on your last post!",
                "image_url": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/chat/img.jpg",
                "status": "seen",
                "is_unread": False,
                "created_at": "2026-08-02T10:00:00Z",
                "updated_at": "2026-08-02T10:00:00Z"
            }
        }
    )


class MessageListResponse(BaseModel):
    other_user: UserSearchItemResponse
    unread_count: int = 0
    total: int = 0
    page: int = 1
    size: int = 20
    offset: int = 0
    has_more: bool = False
    items: List[MessageResponse] = Field(default_factory=list)


class ConversationItemResponse(BaseModel):
    other_user: UserSearchItemResponse
    last_message: Optional[MessageResponse] = None
    unread_count: int = 0
    is_unread: bool = Field(default=False, description="Whether this conversation has unread incoming messages (true if unread_count > 0)")
    updated_at: Optional[datetime] = None


class ConversationListResponse(BaseModel):
    total_unread_conversations: int = 0
    total: int = 0
    page: int = 1
    size: int = 20
    offset: int = 0
    has_more: bool = False
    items: List[ConversationItemResponse] = Field(default_factory=list)


# --- Blocked User List Schemas ---

class BlockedUserItemResponse(BaseModel):
    user_id: str
    full_name: Optional[str] = None
    username: str
    profile_picture: Optional[str] = None
    blocked_at: Optional[datetime] = None


class BlockedUserListResponse(BaseModel):
    total: int = 0
    page: int = 1
    size: int = 20
    offset: int = 0
    has_more: bool = False
    items: List[BlockedUserItemResponse] = Field(default_factory=list)
