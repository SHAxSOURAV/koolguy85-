from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field


class CommentModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    post_id: str
    user_id: str
    username: str
    profile_picture: Optional[str] = None
    content: str
    parent_comment_id: Optional[str] = None
    replies_count: int = Field(default=0, ge=0)
    likes_count: int = Field(default=0, ge=0)
    dislikes_count: int = Field(default=0, ge=0)
    reaction_counts: dict = Field(default_factory=lambda: {"like": 0, "dislike": 0, "love": 0, "fire": 0, "haha": 0})
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class CommentReactionModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    comment_id: str
    post_id: str
    user_id: str
    reaction_type: str = "like"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class PostLikeModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    post_id: str
    user_id: str
    reaction_type: str = "like"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class UserFollowModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    follower_id: str
    following_id: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class UserBlockModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    blocker_id: str
    blocked_id: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SavedPostModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    post_id: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class PostShareModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    post_id: str
    user_id: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class UserHiddenPostModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    post_id: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
