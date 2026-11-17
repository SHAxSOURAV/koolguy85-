from datetime import datetime, timezone
from typing import List, Optional
from pydantic import BaseModel, Field


class UserBuddyItemModel(BaseModel):
    buddy_user_id: str = Field(..., description="User ID of the buddy")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class UserBuddyDocumentModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str = Field(..., description="Owner user ID")
    buddies: List[UserBuddyItemModel] = Field(default_factory=list, description="List of buddy records")
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
