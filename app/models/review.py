import enum
from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field


class ReviewType(str, enum.Enum):
    HOST = "host"    # Review received as a Trip Host (written by a participant)
    BUDDY = "buddy"  # Review received as a Fishing Buddy/Participant (written by the trip host)


class ReviewModel(BaseModel):
    """
    Two-way fishing trip review document stored in 'trip_reviews' collection.
    """
    id: Optional[str] = Field(default=None, alias="_id")
    review_id: str = Field(..., description="Unique review identifier UUID")
    trip_id: str = Field(..., description="Fishing trip ID")
    reviewer_user_id: str = Field(..., description="User ID of reviewer writing the feedback")
    reviewee_user_id: str = Field(..., description="User ID of the angler being reviewed (Host or Buddy)")
    review_type: ReviewType = Field(..., description="'host' if reviewee was the trip host, 'buddy' if reviewee was a participant")
    rating: float = Field(..., ge=1, le=5, description="Star rating from 1.0 to 5.0")
    review_text: Optional[str] = Field(default=None, description="Detailed review comment")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
