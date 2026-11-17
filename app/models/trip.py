import enum
from datetime import datetime, timezone
from typing import List, Optional
from pydantic import BaseModel, Field


class WaterType(str, enum.Enum):
    FRESH = "fresh"
    SALT = "salt"
    BRACKISH = "brackish"


class FishingFrom(str, enum.Enum):
    LAND = "land"
    BOAT = "boat"


class SkillLevel(str, enum.Enum):
    ALL = "all"
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class JoinRequestStatus(str, enum.Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    DECLINED = "declined"
    REJECTED = "declined"  # Backward-compatible alias

    @classmethod
    def _missing_(cls, value):
        if isinstance(value, str) and value.lower() in ("rejected", "reject"):
            return cls.DECLINED
        return super()._missing_(value)


class TripJoinRequestModel(BaseModel):
    request_id: str = Field(..., description="Unique join request ID")
    user_id: str = Field(..., description="User ID requesting to join")
    status: JoinRequestStatus = Field(default=JoinRequestStatus.PENDING, description="Join request status (pending, accepted, declined)")
    requested_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    responded_at: Optional[datetime] = Field(default=None, description="Timestamp when owner accepted/declined")


class TripReviewModel(BaseModel):
    review_id: str = Field(..., description="Unique review ID")
    user_id: str = Field(..., description="User ID of the reviewer")
    rating: float = Field(..., ge=1, le=5, description="Star rating (1 to 5)")
    review_text: Optional[str] = Field(default=None, description="Review comment text")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class TripModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    owner_id: str = Field(..., description="User ID of the trip creator/owner")
    trip_cover_photo: str = Field(..., description="S3 URL for the trip cover image")
    trip_name: str = Field(..., description="Title / Name of the fishing trip")
    water_type: WaterType = Field(..., description="Water type: fresh, salt, brackish")
    fishing_from: FishingFrom = Field(..., description="Fishing location type: land or boat")
    boat_type: Optional[str] = Field(default=None, description="Type of boat (required if fishing_from == 'boat')")
    required_skill_level: SkillLevel = Field(..., description="Required skill level: all, beginner, intermediate, advanced")
    description: str = Field(..., description="Detailed trip description")
    what_to_bring: List[str] = Field(default_factory=list, description="List of equipment/items participants should bring")
    date: str = Field(..., description="Date of trip (e.g. 2026-08-15)")
    time: str = Field(..., description="Start time of trip (e.g. 07:00 AM)")
    start_datetime: Optional[str] = Field(default=None, description="Exact UTC ISO-8601 start timestamp (e.g. 2026-09-21T16:00:00Z)")
    timezone: Optional[str] = Field(default="UTC", description="Trip timezone name or offset (e.g. Asia/Dhaka or +06:00)")
    rsvp_deadline: Optional[str] = Field(default=None, description="Deadline timestamp/date string to join request")
    open_spots: int = Field(..., ge=1, le=6, description="Number of available participant spots (1-6)")
    city: Optional[str] = Field(default=None, description="City where the trip/meeting is located")
    state: Optional[str] = Field(default=None, description="State where the trip/meeting is located")
    meeting_address: str = Field(..., description="Meeting point location address")
    status: str = Field(default="upcoming", description="Trip status: upcoming, completed, cancelled")
    completed_at: Optional[datetime] = Field(default=None, description="Timestamp when owner marked trip completed")
    join_requests: List[TripJoinRequestModel] = Field(default_factory=list, description="List of participant join requests")
    reviews: List[TripReviewModel] = Field(default_factory=list, description="List of trip reviews")
    deleted_for: List[str] = Field(default_factory=list, description="List of user IDs who removed this trip from their history/feed")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
