from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class PostLikeToggleResponse(BaseModel):
    is_liked: bool
    user_reaction: Optional[str] = None
    likes_count: int = Field(default=0, ge=0)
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
    replies_count: int = Field(default=0, ge=0)
    likes_count: int = Field(default=0, ge=0)
    dislikes_count: int = Field(default=0, ge=0)
    reaction_counts: Dict[str, int] = Field(default_factory=lambda: {"like": 0, "dislike": 0, "love": 0, "fire": 0, "haha": 0})
    is_liked: bool = False
    is_disliked: bool = False
    user_reaction: Optional[str] = None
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
                "replies_count": 2,
                "likes_count": 3,
                "dislikes_count": 1,
                "reaction_counts": {"like": 2, "dislike": 1, "love": 1, "fire": 0, "haha": 0},
                "is_liked": True,
                "is_disliked": False,
                "user_reaction": "like",
                "created_at": "2026-08-02T12:00:00Z"
            }
        }
    )


class CommentReactRequest(BaseModel):
    reaction_type: str = Field(
        default="like",
        description="Reaction emoji type: 'like', 'dislike' (or 'unlike'), 'love', 'fire', 'haha', or 'unreact'"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "reaction_type": "like"
            }
        }
    )


class CommentReactionResponse(BaseModel):
    comment_id: str
    is_liked: bool
    is_disliked: bool = False
    user_reaction: Optional[str] = None
    likes_count: int = Field(default=0, ge=0)
    dislikes_count: int = Field(default=0, ge=0)
    reaction_counts: Dict[str, int] = Field(default_factory=lambda: {"like": 0, "dislike": 0, "love": 0, "fire": 0, "haha": 0})
    message: Optional[str] = None

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "comment_id": "64f8a9e102f4a56c7d8e9f20",
                "is_liked": True,
                "is_disliked": False,
                "user_reaction": "love",
                "likes_count": 5,
                "dislikes_count": 0,
                "reaction_counts": {"like": 3, "dislike": 0, "love": 1, "fire": 1, "haha": 0},
                "message": "Reaction updated to love"
            }
        }
    )


class CommentReactorUser(BaseModel):
    user_id: str
    full_name: Optional[str] = None
    username: str
    profile_picture: Optional[str] = None
    reaction_type: str
    created_at: Optional[datetime] = None


class CommentReactionsDetailResponse(BaseModel):
    comment_id: str
    likes_count: int = Field(default=0, ge=0)
    dislikes_count: int = Field(default=0, ge=0)
    reaction_counts: Dict[str, int] = Field(default_factory=lambda: {"like": 0, "dislike": 0, "love": 0, "fire": 0, "haha": 0})
    is_liked: bool = False
    is_disliked: bool = False
    user_reaction: Optional[str] = None
    reactors: List[CommentReactorUser] = Field(default_factory=list)
    total: int = 0
    page: int = 1
    size: int = 20
    has_more: bool = False


class CommentListResponse(BaseModel):
    items: List[CommentResponse]
    total: int = Field(default=0, ge=0)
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
    favorite_fishing: List[str] = Field(
        default_factory=list,
        description="List of user's favorite fishing styles or spots (e.g. land-based, boat, kayak, fly-fishing, deep-sea)"
    )
    followers_count: int = Field(default=0, ge=0)
    following_count: int = Field(default=0, ge=0)
    total_posts_count: int = Field(default=0, ge=0)
    total_reactions_count: int = Field(default=0, ge=0)
    hosted_trips_count: int = Field(default=0, ge=0, description="Total fishing trips hosted by this user")
    joined_trip_count: int = Field(default=0, ge=0, description="Total fishing trips joined by this user as an accepted participant")
    host_rating: float = 0.0
    host_reviews_count: int = Field(default=0, ge=0)
    buddy_rating: float = 0.0
    buddy_reviews_count: int = Field(default=0, ge=0)
    is_following: bool = False
    is_blocked: bool = False
    have_unread_messages: bool = Field(
        default=False,
        description="Whether there are unread messages sent by this user to the viewing user"
    )
    unread_message_count: int = Field(
        default=0,
        ge=0,
        description="Total unread private messages sent by this user to the viewing user"
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "user_id": "6a6edb134db9b6b7b33c274b",
                "full_name": "Sadim Hasan update",
                "username": "Check Done",
                "profile_picture": "https://reelcircle-media-us-east-1.s3.us-east-1.amazonaws.com/profile_pictures/6a6edb134db9b6b7b33c274b_7429accb_profile-1790061914851.jpg",
                "city": "Mohakhali",
                "state": "Dhaka",
                "experience_label": "advanced",
                "favorite_fishing": [
                    "land-based"
                ],
                "followers_count": 3,
                "following_count": 3,
                "total_posts_count": 18,
                "total_reactions_count": 12,
                "hosted_trips_count": 5,
                "joined_trip_count": 2,
                "host_rating": 0.0,
                "host_reviews_count": 0,
                "buddy_rating": 0.0,
                "buddy_reviews_count": 0,
                "is_following": True,
                "is_blocked": False,
                "have_unread_messages": False,
                "unread_message_count": 0
            }
        }
    )



class FollowToggleResponse(BaseModel):
    is_following: bool
    followers_count: int = Field(default=0, ge=0)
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
    total_reactions: int = Field(default=0, ge=0)
    items: List[PostReactionUserSummary]
    total: int = Field(default=0, ge=0)
    page: int
    size: int
    offset: int = 0
    has_more: bool


class SavePostResponse(BaseModel):
    is_saved: bool
    message: str


# --- Follower & Following List Schemas ---

class FollowerUserItemResponse(BaseModel):
    user_id: str
    username: str
    full_name: Optional[str] = None
    profile_picture: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    experience_label: Optional[str] = None
    is_following: bool = Field(default=False, description="Whether the authenticated user is following this user back (mutual follow status)")
    is_mutual: bool = Field(default=False, description="Whether both users follow each other")
    followers_count: int = Field(default=0, ge=0, description="Total followers count of this user")
    total_posts_count: int = Field(default=0, ge=0, description="Total posts published by this user")
    followed_at: Optional[datetime] = Field(default=None, description="Timestamp when this user started following")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "user_id": "64f8a9e102f4a56c7d8e9f01",
                "username": "@CaptainJack",
                "full_name": "Jack Dawson",
                "profile_picture": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/profile_pictures/user123.jpg",
                "city": "Miami",
                "state": "Florida",
                "experience_label": "Pro Angler",
                "is_following": True,
                "is_mutual": True,
                "followers_count": 240,
                "total_posts_count": 35,
                "followed_at": "2026-08-15T09:30:00Z"
            }
        }
    )


class FollowerListResponse(BaseModel):
    total: int = Field(default=0, ge=0, description="Total number of followers matching the criteria")
    page: int = Field(default=1, ge=1, description="Current page number")
    size: int = Field(default=20, ge=1, description="Number of items per page")
    offset: int = Field(default=0, ge=0, description="Pagination offset")
    has_more: bool = Field(default=False, description="True if more pages are available")
    items: List[FollowerUserItemResponse] = Field(default_factory=list, description="Paginated list of follower users")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "total": 1,
                "page": 1,
                "size": 20,
                "offset": 0,
                "has_more": False,
                "items": [
                    {
                        "user_id": "64f8a9e102f4a56c7d8e9f01",
                        "username": "@CaptainJack",
                        "full_name": "Jack Dawson",
                        "profile_picture": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/profile_pictures/user123.jpg",
                        "city": "Miami",
                        "state": "Florida",
                        "experience_label": "Pro Angler",
                        "is_following": True,
                        "is_mutual": True,
                        "followers_count": 240,
                        "total_posts_count": 35,
                        "followed_at": "2026-08-15T09:30:00Z"
                    }
                ]
            }
        }
    )


class FollowingUserItemResponse(BaseModel):
    user_id: str
    username: str
    full_name: Optional[str] = None
    profile_picture: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    experience_label: Optional[str] = None
    is_following: bool = Field(default=True, description="Always true since this is a list of users you follow")
    is_mutual: bool = Field(default=False, description="Whether this user follows you back")
    followers_count: int = Field(default=0, ge=0, description="Total followers count of this user")
    total_posts_count: int = Field(default=0, ge=0, description="Total posts published by this user")
    followed_at: Optional[datetime] = Field(default=None, description="Timestamp when you followed this user")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "user_id": "64f8a9e102f4a56c7d8e9f02",
                "username": "@OceanExplorer",
                "full_name": "Sarah Connor",
                "profile_picture": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/profile_pictures/user456.jpg",
                "city": "Key West",
                "state": "Florida",
                "experience_label": "Intermediate",
                "is_following": True,
                "is_mutual": False,
                "followers_count": 1150,
                "total_posts_count": 82,
                "followed_at": "2026-08-10T14:15:00Z"
            }
        }
    )


class FollowingListResponse(BaseModel):
    total: int = Field(default=0, ge=0, description="Total number of following users matching the criteria")
    page: int = Field(default=1, ge=1, description="Current page number")
    size: int = Field(default=20, ge=1, description="Number of items per page")
    offset: int = Field(default=0, ge=0, description="Pagination offset")
    has_more: bool = Field(default=False, description="True if more pages are available")
    items: List[FollowingUserItemResponse] = Field(default_factory=list, description="Paginated list of followed users")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "total": 1,
                "page": 1,
                "size": 20,
                "offset": 0,
                "has_more": False,
                "items": [
                    {
                        "user_id": "64f8a9e102f4a56c7d8e9f02",
                        "username": "@OceanExplorer",
                        "full_name": "Sarah Connor",
                        "profile_picture": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/profile_pictures/user456.jpg",
                        "city": "Key West",
                        "state": "Florida",
                        "experience_label": "Intermediate",
                        "is_following": True,
                        "is_mutual": False,
                        "followers_count": 1150,
                        "total_posts_count": 82,
                        "followed_at": "2026-08-10T14:15:00Z"
                    }
                ]
            }
        }
    )
