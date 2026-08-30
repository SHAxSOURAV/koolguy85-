from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class PostLikeToggleResponse(BaseModel):
    is_liked: bool
    user_reaction: Optional[str] = None
    likes_count: int
    reaction_counts: Dict[str, int] = Field(default_factory=lambda: {"like": 0, "love": 0, "fire": 0, "haha": 0})


class CommentCreateRequest(BaseModel):
    content: str = Field(..., min_length=1, max_length=1000, description="Comment content")
    parent_comment_id: Optional[str] = Field(None, description="Optional parent comment ID for replies")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "content": "Very Good"
            }
        }
    )


class CommentResponse(BaseModel):
    id: str
    post_id: str
    user_id: str
    username: str
    profile_picture: Optional[str] = None
    content: str
    parent_comment_id: Optional[str] = None
    replies_count: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "64f8a9e102f4a56c7d8e9f20",
                "post_id": "64f8a9e102f4a56c7d8e9f05",
                "user_id": "64f8a9e102f4a56c7d8e9f01",
                "username": "@johndoe",
                "profile_picture": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/profile_pictures/user123.jpg",
                "content": "Awesome post!",
                "parent_comment_id": None,
                "created_at": "2026-08-02T12:00:00Z"
            }
        }
    )


class CommentListResponse(BaseModel):
    items: List[CommentResponse]
    total: int
    page: int
    size: int
    offset: int = 0
    has_more: bool


class UserProfileResponse(BaseModel):
    user_id: str
    full_name: Optional[str] = None
    username: str
    profile_picture: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    experience_label: Optional[str] = None
    followers_count: int = 0
    following_count: int = 0
    total_posts_count: int = 0
    total_reactions_count: int = 0
    host_rating: float = 0.0
    host_reviews_count: int = 0
    buddy_rating: float = 0.0
    buddy_reviews_count: int = 0
    is_following: bool = False
    is_blocked: bool = False

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "user_id": "64f8a9e102f4a56c7d8e9f01",
                "full_name": "Sadim Hasan",
                "username": "@Sadim3242",
                "profile_picture": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/profile_pictures/user123.jpg",
                "city": "Mohakhali",
                "state": "Dhaka",
                "experience_label": "intermediate",
                "followers_count": 150,
                "following_count": 45,
                "total_posts_count": 12,
                "total_reactions_count": 340,
                "host_rating": 4.9,
                "host_reviews_count": 8,
                "buddy_rating": 5.0,
                "buddy_reviews_count": 4,
                "is_following": True,
                "is_blocked": False
            }
        }
    )



class FollowToggleResponse(BaseModel):
    is_following: bool
    followers_count: int
    message: str


class BlockToggleResponse(BaseModel):
    is_blocked: bool
    message: str


class PostReactionUserSummary(BaseModel):
    user_id: str
    username: str
    full_name: Optional[str] = None
    profile_picture: Optional[str] = None
    reaction_type: str
    created_at: Optional[datetime] = None


class PostReactionsDetailResponse(BaseModel):
    reaction_counts: Dict[str, int] = Field(default_factory=lambda: {"like": 0, "love": 0, "fire": 0, "haha": 0})
    total_reactions: int = 0
    items: List[PostReactionUserSummary]
    total: int
    page: int
    size: int
    offset: int = 0
    has_more: bool


class SavePostResponse(BaseModel):
    is_saved: bool
    message: str
