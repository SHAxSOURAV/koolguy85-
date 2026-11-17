from datetime import datetime, timezone
from typing import List, Optional
from pydantic import BaseModel, Field


class UserMessageModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    sender_id: str
    recipient_id: str
    content: Optional[str] = None
    image_url: Optional[str] = None
    status: str = "sent"  # "sent", "delivered", "seen"
    deleted_for: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
