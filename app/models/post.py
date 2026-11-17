from datetime import datetime, timezone
from typing import List, Optional
from pydantic import BaseModel, Field


class PostAuthorSummary(BaseModel):
    user_id: str
    full_name: Optional[str] = None
    username: Optional[str] = None
    profile_picture: Optional[str] = None


class PostModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    author: Optional[PostAuthorSummary] = None
    title: Optional[str] = None
    images: List[str] = Field(default_factory=list)
    city: Optional[str] = None
    hashtags: List[str] = Field(default_factory=list)
    likes_count: int = Field(default=0, ge=0)
    comments_count: int = Field(default=0, ge=0)
    views_count: int = Field(default=0, ge=0)
    shares_count: int = Field(default=0, ge=0)
    is_pinned: bool = False
    is_archived: bool = False
    is_reported: bool = False
    report_count: int = Field(default=0, ge=0)
    is_hidden: bool = False
    hidden_reason: Optional[str] = None
    is_deleted: bool = False
    deleted_at: Optional[datetime] = None
    deleted_reason: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
