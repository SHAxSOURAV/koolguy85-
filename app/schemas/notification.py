from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class UserNotificationResponse(BaseModel):
    id: str
    user_id: str
    type: str = Field(..., description="Notification type: 'FOLLOW', 'REACTION', 'COMMENT', 'MESSAGE', 'SUPPORT_TICKET', 'TRIP_CREATED', 'TRIP_UPDATED', 'TRIP_CANCELLED', 'TRIP_JOIN_REQUEST', 'TRIP_JOIN_ACCEPTED', 'TRIP_JOIN_DECLINED', 'TRIP_MEMBER_LEFT', 'TRIP_REQUEST_CANCELLED', 'TRIP_COMPLETED', 'TRIP_REVIEW', 'USER_REVIEW', 'TRIP_REMINDER_24H', 'TRIP_REMINDER_2H', 'TRIP_REVIEW_PROMPT', 'HAZARD_ALERT', 'VERIFICATION_APPROVED', 'VERIFICATION_REJECTED'")
    title: str
    message: str
    target_id: str = Field(..., description="Deep-link target ID: follower_id for FOLLOW, post_id for REACTION/COMMENT, ticket_id for SUPPORT_TICKET")
    comment_id: Optional[str] = Field(None, description="Optional specific comment ID for COMMENT notifications")
    sender_id: Optional[str] = None
    sender_name: Optional[str] = None
    sender_avatar: Optional[str] = None
    is_read: bool = False
    created_at: Optional[datetime] = None

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": "6a6f105710a995a1425ad045",
                "user_id": "6a6ee38837f2fb301327adf8",
                "type": "REACTION",
                "title": "New Post Reaction",
                "message": "User Beta reacted (fire) to your post.",
                "target_id": "6a6eecd3605bef18b53c7cb7",
                "sender_id": "6a6ee9f965a42ceecb38f94f",
                "sender_name": "User Beta",
                "sender_avatar": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/profile_pictures/user2.jpg",
                "is_read": False,
                "created_at": "2026-08-02T09:40:00Z"
            }
        }
    )


class NotificationListResponse(BaseModel):
    unread_count: int = 0
    total: int = 0
    page: int = 1
    size: int = 20
    offset: int = 0
    has_more: bool = False
    items: List[UserNotificationResponse] = Field(default_factory=list)
