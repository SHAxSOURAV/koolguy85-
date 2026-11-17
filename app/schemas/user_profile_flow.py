from datetime import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field
from app.models.post import PostAuthorSummary


class UserProfileViewCountResponse(BaseModel):
    username: str
    full_name: Optional[str] = None
    profile_picture: Optional[str] = None
    followers_count: int = 0
    total_post_count: int = 0
    total_reaction_count: int = 0
    host_rating: float = Field(default=0.0, ge=0.0, le=5.0, description="Average review rating received as a Trip Host")
    host_reviews_count: int = Field(default=0, ge=0, description="Total reviews received as a Trip Host")
    buddy_rating: float = Field(default=0.0, ge=0.0, le=5.0, description="Average review rating received as a Fishing Buddy/Participant")
    buddy_reviews_count: int = Field(default=0, ge=0, description="Total reviews received as a Fishing Buddy/Participant")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "username": "@fatulama3212",
                "full_name": "Fatema Akhter",
                "profile_picture": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/profile_pictures/user.png",
                "followers_count": 150,
                "total_post_count": 12,
                "total_reaction_count": 340,
                "host_rating": 4.9,
                "host_reviews_count": 12,
                "buddy_rating": 5.0,
                "buddy_reviews_count": 4,
            }
        }
    )


class UserPostCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=500, description="Post title or content description")
    images: List[str] = Field(default_factory=list, description="List of image URLs")
    city: Optional[str] = Field(None, description="City or location name")
    hashtags: List[str] = Field(default_factory=list, description="List of hashtags (e.g. ['#tech', '#fun'])")


class UserPostUpdateRequest(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=500, description="Post title or content description")
    images: Optional[List[str]] = Field(None, description="List of image URLs")
    city: Optional[str] = Field(None, description="City or location name")
    hashtags: Optional[List[str]] = Field(None, description="List of hashtags")


class UserPostItemResponse(BaseModel):
    id: str
    user_id: str
    author: Optional[PostAuthorSummary] = None
    title: Optional[str] = None
    images: List[str] = Field(default_factory=list)
    city: Optional[str] = None
    hashtags: List[str] = Field(default_factory=list)
    reaction_count: int = 0
    top_3_reactions: List[str] = Field(default_factory=list)
    reaction_counts: Dict[str, int] = Field(default_factory=lambda: {"like": 0, "love": 0, "fire": 0, "haha": 0})
    comment_count: int = 0
    share_count: int = 0
    views_count: int = 0
    is_saved: bool = False
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "64f8a9e102f4a56c7d8e9f05",
                "user_id": "64f8a9e102f4a56c7d8e9f01",
                "author": {
                    "user_id": "64f8a9e102f4a56c7d8e9f01",
                    "full_name": "Fatema Akhter",
                    "username": "@fatulama3212",
                    "profile_picture": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/profile_pictures/user.png"
                },
                "title": "My New Fishing Adventure",
                "images": ["https://example.com/photo.jpg"],
                "city": "Dhaka",
                "hashtags": ["#adventure", "#fishing"],
                "reaction_count": 45,
                "top_3_reactions": ["love", "fire", "like"],
                "reaction_counts": {
                    "like": 10,
                    "love": 25,
                    "fire": 10,
                    "haha": 0
                },
                "comment_count": 12,
                "share_count": 5,
                "views_count": 120,
                "created_at": "2026-08-02T06:29:53.132000",
                "updated_at": "2026-08-02T06:29:53.132000"
            }
        }
    )


class UserPostListResponse(BaseModel):
    items: List[UserPostItemResponse]
    total: int
    page: int
    size: int
    offset: int = 0
    has_more: bool


class UserUnreadMessagesResponse(BaseModel):
    have_unread_messages: bool = Field(
        default=False,
        description="Flag indicating if the authenticated user has pending unread direct messages (True when unread_message_count > 0, False otherwise)."
    )
    unread_message_count: int = Field(
        default=0,
        ge=0,
        description="Total cumulative count of unread private messages received where status != 'seen' and message is not deleted."
    )
    unread_conversations_count: int = Field(
        default=0,
        ge=0,
        description="Total count of distinct active chats/senders who have sent at least one unread message to the user."
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "have_unread_messages": True,
                "unread_message_count": 5,
                "unread_conversations_count": 2,
            }
        }
    )


class UserUnreadNotificationsResponse(BaseModel):
    have_unread_notifications: bool = Field(
        default=False,
        description="Flag indicating if the authenticated user has pending unread in-app bell notifications (True when unread_notification_count > 0, False otherwise)."
    )
    unread_notification_count: int = Field(
        default=0,
        ge=0,
        description="Total count of unread in-app bell notifications in user_notifications where user_id matches and is_read == false."
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "have_unread_notifications": True,
                "unread_notification_count": 14,
            }
        }
    )

