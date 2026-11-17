from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field


class UserNotificationModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    type: str  # "FOLLOW", "REACTION", "COMMENT", "MESSAGE", "SUPPORT_TICKET", "TRIP_CREATED", "TRIP_UPDATED", "TRIP_CANCELLED", "TRIP_JOIN_REQUEST", "TRIP_JOIN_ACCEPTED", "TRIP_JOIN_DECLINED", "TRIP_MEMBER_LEFT", "TRIP_REQUEST_CANCELLED", "TRIP_COMPLETED", "TRIP_REVIEW", "USER_REVIEW", "TRIP_REMINDER_24H", "TRIP_REMINDER_2H", "TRIP_REVIEW_PROMPT", "HAZARD_ALERT", "VERIFICATION_APPROVED", "VERIFICATION_REJECTED"
    title: str
    message: str
    target_id: str
    comment_id: Optional[str] = None
    sender_id: Optional[str] = None
    sender_name: Optional[str] = None
    sender_avatar: Optional[str] = None
    is_read: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
