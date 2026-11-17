from datetime import datetime, timezone
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


class AdminNotificationModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    type: str = "USER_ONBOARDED"
    title: str
    message: str
    user_id: str
    data: Optional[Dict[str, Any]] = None
    deep_link: Optional[str] = None
    is_read: bool = False
    read_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
