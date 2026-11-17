from datetime import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field
from app.models.review import ReviewType
from app.schemas.trip import TripMemberSummary


class TripReviewRequest(BaseModel):
    reviewee_user_id: Optional[str] = Field(
        None,
        description="Target user ID being reviewed. Required when Host is reviewing a Buddy. Optional when Buddy reviews Host (defaults to trip owner).",
        examples=["66cd9876543210fedcba4321"],
    )
    rating: float = Field(
        ...,
        ge=1,
        le=5,
        description="Star rating from 1.0 to 5.0",
        examples=[5.0],
    )
    review_text: Optional[str] = Field(
        default=None,
        description="Detailed review feedback comment (optional)",
        examples=["Awesome host! Organized the boat spot perfectly and gave great tips."],
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "reviewee_user_id": "66cd9876543210fedcba4321",
                "rating": 5.0,
                "review_text": "Awesome host! Organized the boat spot perfectly and gave great tips."
            }
        }
    )


class TripReviewResponse(BaseModel):
    review_id: str = Field(..., description="Unique review ID")
    trip_id: str = Field(..., description="Fishing trip ID")
    review_type: str = Field(..., description="'host' if reviewee was the host, 'buddy' if reviewee was a participant")
    reviewer: TripMemberSummary = Field(..., description="Angler who wrote the review")
    reviewee: TripMemberSummary = Field(..., description="Angler who received the review")
    rating: float = Field(..., description="Star rating (1 to 5)")
    review_text: Optional[str] = Field(default=None, description="Review comment text")
    created_at: Optional[datetime] = None

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "review_id": "r987654321",
                "trip_id": "66cd11112222333344445555",
                "review_type": "host",
                "reviewer": {
                    "user_id": "66cd1234567890abcdef1234",
                    "full_name": "Ben Angler",
                    "username": "@ben_angler",
                    "profile_picture": "https://reelcircle-media.s3.amazonaws.com/avatars/ben.jpg",
                    "is_verified": True

                },
                "reviewee": {
                    "user_id": "66cd9876543210fedcba4321",
                    "full_name": "John Captain",
                    "username": "@captain_john",
                    "profile_picture": "https://reelcircle-media.s3.amazonaws.com/avatars/john.jpg",
                    "is_verified": True

                },
                "rating": 5.0,
                "review_text": "Great trip host! Knowledgeable and on time.",
                "created_at": "2026-08-29T12:00:00Z"
            }
        }
    )


class TripReviewListResponse(BaseModel):
    items: List[TripReviewResponse] = Field(default_factory=list, description="Paginated list of trip reviews")
    total: int = Field(0, description="Total matching reviews count")
    average_rating: float = Field(0.0, description="Overall average rating across all reviews for this trip")
    host_average_rating: float = Field(0.0, description="Average rating received by the Trip Host")
    buddy_average_rating: float = Field(0.0, description="Average rating received by Fishing Buddies")
    page: int = Field(1, description="Current page number")
    size: int = Field(10, description="Items per page")
    offset: int = Field(0, description="Pagination offset")
    has_more: bool = Field(False, description="Whether more reviews exist")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "items": [],
                "total": 4,
                "average_rating": 4.8,
                "host_average_rating": 5.0,
                "buddy_average_rating": 4.6,
                "page": 1,
                "size": 10,
                "offset": 0,
                "has_more": False
            }
        }
    )


class UserReviewsSummary(BaseModel):
    total_reviews: int = Field(0, description="Total count of reviews received in this role")
    average_rating: float = Field(0.0, description="Average star rating received in this role")


class UserProfileReviewsResponse(BaseModel):
    user_id: str = Field(..., description="Target user ID")
    host_summary: UserReviewsSummary = Field(
        default_factory=UserReviewsSummary,
        description="Aggregated review metrics received when this user acted as a Trip Host",
    )
    buddy_summary: UserReviewsSummary = Field(
        default_factory=UserReviewsSummary,
        description="Aggregated review metrics received when this user joined trips as a Fishing Buddy",
    )
    filter_applied: str = Field("all", description="Current review type filter: 'all', 'host', or 'buddy'")
    items: List[TripReviewResponse] = Field(default_factory=list, description="Paginated reviews received")
    total: int = Field(0, description="Total reviews count for the applied filter")
    page: int = Field(1, description="Current page number")
    size: int = Field(10, description="Items per page")
    offset: int = Field(0, description="Pagination offset")
    has_more: bool = Field(False, description="Whether more reviews exist")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "user_id": "66cd9876543210fedcba4321",
                "host_summary": {
                    "total_reviews": 12,
                    "average_rating": 4.9
                },
                "buddy_summary": {
                    "total_reviews": 5,
                    "average_rating": 4.7
                },
                "filter_applied": "all",
                "items": [],
                "total": 17,
                "page": 1,
                "size": 10,
                "offset": 0,
                "has_more": False
            }
        }
    )
