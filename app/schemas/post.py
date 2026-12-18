from datetime import datetime
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, ConfigDict, Field
from app.models.post import PostAuthorSummary


class PostResponse(BaseModel):
    id: str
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
    is_liked: bool = False
    is_saved: bool = False
    is_shared: bool = False
    is_hidden_by_me: bool = False
    user_reaction: Optional[str] = None
    reaction_counts: Dict[str, int] = Field(default_factory=lambda: {"like": 0, "love": 0, "fire": 0, "haha": 0})
    is_pinned: bool = False
    is_archived: bool = False
    is_advertisement: bool = False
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
                    "full_name": "Sadim Hasan",
                    "username": "@Sadim3242",
                    "profile_picture": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/profile_pictures/user123.jpg"
                },
                "title": "Beautiful Sunset at Mohakhali Lake",
                "images": [
                    "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/posts/64f8a9e102f4a56c7d8e9f01_img1.jpg"
                ],
                "city": "Mohakhali",
                "hashtags": ["#sunset", "#nature", "#travel"],
                "likes_count": 12,
                "comments_count": 3,
                "views_count": 45,
                "is_pinned": False,
                "is_archived": False,
                "is_advertisement": False,
                "created_at": "2026-08-02T10:00:00Z",
                "updated_at": "2026-08-02T10:00:00Z"
            }
        }
    )


from app.schemas.advertisement import FeedAdvertisementItem


class PostListResponse(BaseModel):
    items: List[Union[FeedAdvertisementItem, PostResponse]]
    total: int
    page: int
    size: int
    offset: int = 0
    has_more: bool
    advertisement: Optional[FeedAdvertisementItem] = Field(
        None,
        description="Top-level active sponsored advertisement banner for community feed (backward compatible)",
    )
    injected_advertisements: List[FeedAdvertisementItem] = Field(
        default_factory=list,
        description="List of active sponsored advertisement cards with their exact post milestone placement index (e.g. insert_after_post_index: 5, 10)",
    )
    ad_feed_interval: int = Field(
        5,
        description="Current dashboard-configured ad frequency interval (number of posts between sponsored ad cards)",
    )
    algorithm_used: str = Field(
        "smart",
        description="Feed ranking algorithm applied: 'smart' (Instagram/Facebook hybrid engagement & affinity) or 'latest' (chronological)",
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "items": [],
                "total": 0,
                "page": 1,
                "size": 10,
                "offset": 0,
                "has_more": False,
                "ad_feed_interval": 5,
                "algorithm_used": "smart",
                "injected_advertisements": []
            }
        }
    )



class HashtagCreatorSummary(BaseModel):
    user_id: str
    full_name: Optional[str] = None
    username: str
    profile_picture: Optional[str] = None


class HashtagResponse(BaseModel):
    id: str
    name: str
    posts_count: int = Field(default=0, ge=0)
    creators: List[HashtagCreatorSummary] = Field(default_factory=list)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": "b822d64a22b07e7ef8ad4f00",
                "name": "#tech",
                "posts_count": 12,
                "creators": [
                    {
                        "user_id": "64f8a9e102f4a56c7d8e9f01",
                        "full_name": "Sadim Hasan",
                        "username": "@Sadim3242",
                        "profile_picture": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/profile_pictures/user123.jpg"
                    }
                ]
            }
        }
    )


class HashtagListResponse(BaseModel):
    items: List[HashtagResponse]
    total: int = Field(default=0, ge=0)


class SharePostResponse(BaseModel):
    post_id: str
    share_url: str
    shares_count: int = Field(default=0, ge=0)
    title: Optional[str] = None
    message: str
    already_shared: bool = False

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "post_id": "64f8a9e102f4a56c7d8e9f05",
                "share_url": "http://10.10.28.191:7777/api/v1/posts/64f8a9e102f4a56c7d8e9f05",
                "shares_count": 1,
                "title": "Beautiful Sunset at Mohakhali Lake",
                "message": "Check out this community post on Marine Social Navigation!"
            }
        }
    )


class PostHideToggleResponse(BaseModel):
    post_id: str
    is_hidden: bool = Field(description="Whether the post is now hidden from the authenticated user's feed")
    message: str

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "post_id": "64f8a9e102f4a56c7d8e9f05",
                "is_hidden": True,
                "message": "Post hidden from your feed successfully."
            }
        }
    )


class PostPatchRequest(BaseModel):
    title: Optional[str] = Field(None, description="Optional updated post title/caption")
    city: Optional[str] = Field(None, description="Optional updated city name")
    hashtags: Optional[Any] = Field(None, description="Optional updated hashtags (list of strings or comma-separated string)")
    images: Optional[List[str]] = Field(None, description="Optional list of existing image URLs to retain or reorder")
    is_pinned: Optional[bool] = Field(None, description="Optional pin/unpin status on user profile")
    is_archived: Optional[bool] = Field(None, description="Optional archive/unarchive status")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "Updated post title/caption",
                "city": "Miami, FL",
                "hashtags": ["#fishing", "#bass"],
                "images": [
                    "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/posts/64f8a9e102f4a56c7d8e9f01_img1.jpg"
                ],
                "is_pinned": False,
                "is_archived": False
            }
        }
    )

