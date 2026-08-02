from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field


class UserNotificationModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    type: str  # "FOLLOW", "REACTION", "COMMENT", "SUPPORT_TICKET"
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
