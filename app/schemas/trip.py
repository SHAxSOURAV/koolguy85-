from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field
from app.models.trip import FishingFrom, JoinRequestStatus, SkillLevel, WaterType


class TripOwnerSummary(BaseModel):
    owner_id: str = Field(..., description="Trip creator user ID")
    owner_name: Optional[str] = Field(None, description="Trip creator full name")
    owner_username: Optional[str] = Field(None, description="Trip creator username (@username)")
    owner_profile_picture: Optional[str] = Field(None, description="Trip creator profile picture S3 URL")
    owner_is_verified: bool = Field(False, description="Whether creator is identity verified")
    host_rating: float = Field(default=0.0, description="Host rating received across hosted trips")
    buddy_rating: float = Field(default=0.0, description="Buddy rating received as participant")
    unread_message_count: int = Field(0, description="Total unread private messages received from the trip owner")
    has_unread_messages: bool = Field(False, description="Whether there are any unread messages from the trip owner (true if unread_message_count > 0)")


class TripMemberSummary(BaseModel):
    user_id: str = Field(..., description="Joined user ID")
    email: Optional[str] = Field(None, description="User email address")
    full_name: Optional[str] = Field(None, description="Joined user full name")
    username: Optional[str] = Field(None, description="Joined user username")
    profile_picture: Optional[str] = Field(None, description="Joined user profile picture URL")
    city: Optional[str] = Field(None, description="User city")
    state: Optional[str] = Field(None, description="User state")
    host_rating: float = Field(default=0.0, description="Host rating received across hosted trips")
    buddy_rating: float = Field(default=0.0, description="Buddy rating received as participant")
    is_identity_verified: bool = Field(False, description="Whether member is identity verified")
    is_verified: bool = Field(False, description="Whether member is verified")
    joined_at: Optional[datetime] = Field(None, description="Timestamp when request was accepted")
    unread_message_count: int = Field(0, description="Total unread private messages received from this confirmed member")
    has_unread_messages: bool = Field(False, description="Whether there are any unread messages from this confirmed member (true if unread_message_count > 0)")



class TripJoinRequestResponse(BaseModel):
    request_id: str = Field(..., description="Unique join request ID")
    user: TripMemberSummary = Field(..., description="User info submitting join request")
    status: JoinRequestStatus = Field(..., description="Join request status (pending, accepted, declined)")
    requested_at: Optional[datetime] = None


class TripJoinRequestListResponse(BaseModel):
    items: List[TripJoinRequestResponse] = Field(default_factory=list, description="Paginated list of join requests")
    total: int = Field(0, description="Total join requests count")
    page: int = Field(1, description="Current page number")
    size: int = Field(10, description="Page size")
    offset: int = Field(0, description="Pagination offset")
    has_more: bool = Field(False, description="Whether more requests exist")


class TripMemberListResponse(BaseModel):
    items: List[TripMemberSummary] = Field(default_factory=list, description="Paginated list of confirmed trip members")
    total: int = Field(0, description="Total confirmed member count")
    page: int = Field(1, description="Current page number")
    size: int = Field(10, description="Page size")
    offset: int = Field(0, description="Pagination offset")
    has_more: bool = Field(False, description="Whether more members exist")


class TripResponse(BaseModel):
    id: str = Field(..., description="Unique trip document ID")
    trip_name: str = Field(..., description="Trip name/title")
    trip_cover_photo: str = Field(..., description="Trip cover photo S3 URL")
    water_type: WaterType = Field(..., description="Water type: fresh, salt, brackish")
    fishing_from: FishingFrom = Field(..., description="Fishing from: land or boat")
    boat_type: Optional[str] = Field(None, description="Boat type (if fishing_from == boat)")
    required_skill_level: SkillLevel = Field(..., description="Required skill level: all, beginner, intermediate, advanced")
    description: str = Field(..., description="Detailed description")
    what_to_bring: List[str] = Field(default_factory=list, description="List of equipment/items participants should bring")
    date: str = Field(..., description="Date of trip (localized to viewer timezone if provided, otherwise venue date)")
    time: str = Field(..., description="Start time of trip (localized to viewer timezone if provided, otherwise venue time)")
    start_datetime: Optional[str] = Field(None, description="Exact UTC ISO-8601 start timestamp")
    timezone: Optional[str] = Field("UTC", description="Trip timezone name or offset (viewer timezone if provided, otherwise venue timezone)")
    venue_date: Optional[str] = Field(None, description="Trip local date at the physical venue location")
    venue_time: Optional[str] = Field(None, description="Trip local start time at the physical venue location")
    venue_timezone: Optional[str] = Field(None, description="Original physical venue timezone (e.g. 'Asia/Dhaka')")
    rsvp_deadline: Optional[str] = Field(None, description="Deadline to join request")
    is_rsvp_closed: bool = Field(False, description="Whether the RSVP deadline to request to join has passed")
    open_spots: int = Field(..., ge=0, description="Available remaining spots count")
    city: Optional[str] = Field(None, description="City location of the trip")
    state: Optional[str] = Field(None, description="State location of the trip")
    meeting_address: Optional[str] = Field(None, description="Meeting location address (only visible to owner and approved/joined members)")
    status: str = Field("upcoming", description="Trip status: upcoming, completed, cancelled")
    completed_at: Optional[datetime] = Field(None, description="Timestamp when trip was marked completed")
    trip_rating: float = Field(default=0.0, description="Average rating of all host and buddy reviews for this trip")
    owner: TripOwnerSummary = Field(..., description="Trip creator details")
    joined_members: List[TripMemberSummary] = Field(default_factory=list, description="List of accepted participants")
    total_member_already_join: int = Field(0, description="Count of accepted participants already joined")
    is_owner: bool = Field(False, description="Whether current authenticated user is the owner of this trip")
    my_join_status: Optional[str] = Field("none", description="Current user's join request status (none, pending, accepted, declined)")
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "64f8a9e102f4a56c7d8e9f55",
                "trip_name": "Florida Keys Bass Fishing Trip",
                "trip_cover_photo": "https://s3.amazonaws.com/trips/cover.jpg",
                "water_type": "fresh",
                "fishing_from": "boat",
                "boat_type": "Bass Boat 21ft",
                "required_skill_level": "all",
                "description": "Join us for an exciting early morning bass fishing trip!",
                "what_to_bring": ["Fishing rod", "Tackle box", "Life vest", "Sunblock"],
                "date": "2026-08-20",
                "time": "06:30 AM",
                "start_datetime": "2026-08-20T10:30:00Z",
                "timezone": "America/New_York",
                "rsvp_deadline": "2026-08-18T23:59:59Z",
                "is_rsvp_closed": False,
                "open_spots": 3,
                "city": "Key Largo",
                "state": "FL",
                "meeting_address": "123 Marina Bay Way, Key Largo, FL",
                "status": "upcoming",
                "completed_at": None,
                "trip_rating": 4.8,
                "owner": {
                    "owner_id": "64f8a9e102f4a56c7d8e9f01",
                    "owner_name": "John Angler",
                    "owner_username": "@johnangler",
                    "owner_profile_picture": "https://s3.amazonaws.com/profile.jpg",
                    "owner_is_verified": True,
                    "host_rating": 4.9,
                    "buddy_rating": 5.0,
                    "unread_message_count": 0,
                    "has_unread_messages": False,
                },
                "joined_members": [],
                "total_member_already_join": 0,
                "is_owner": True,
                "my_join_status": "none",
                "created_at": "2026-08-05T10:00:00Z",
                "updated_at": "2026-08-05T10:00:00Z"
            }
        }
    )


class TripStatusDetailResponse(BaseModel):
    trip_id: str = Field(..., description="Trip ID")
    status: str = Field(..., description="Status: upcoming, completed, cancelled")
    is_completed: bool = Field(False, description="Whether trip has been marked completed")
    is_rsvp_closed: bool = Field(False, description="Whether the RSVP deadline to request to join has passed")
    start_datetime: Optional[str] = Field(None, description="Parsed ISO start datetime if available")
    timezone: Optional[str] = Field("UTC", description="Trip timezone name or offset (viewer timezone if provided)")
    venue_timezone: Optional[str] = Field(None, description="Original physical venue timezone (e.g. 'Asia/Dhaka')")
    remaining_seconds: int = Field(0, description="Countdown remaining seconds until trip start date/time (0 if past or completed)")
    formatted_time_remaining: Optional[str] = Field(None, description="Human readable remaining time countdown string")
    completed_at: Optional[datetime] = Field(None, description="Completion timestamp if completed")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "trip_id": "64f8a9e102f4a56c7d8e9f55",
                "status": "upcoming",
                "is_completed": False,
                "is_rsvp_closed": False,
                "start_datetime": "2026-08-20T06:30:00Z",
                "remaining_seconds": 1285200,
                "formatted_time_remaining": "14 days, 20 hours, 30 mins",
                "completed_at": None
            }
        }
    )


class TripReviewRequest(BaseModel):
    rating: float = Field(..., ge=1, le=5, description="Star rating from 1 to 5")
    review_text: Optional[str] = Field(default=None, description="Detailed review comment text (optional)")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "rating": 5.0,
                "review_text": "Awesome fishing trip! Great boat, smooth organization, and caught plenty of bass."
            }
        }
    )


class TripReviewResponse(BaseModel):
    review_id: str = Field(..., description="Unique review ID")
    trip_id: str = Field(..., description="Trip ID")
    user: TripMemberSummary = Field(..., description="Reviewer profile summary")
    rating: float = Field(..., description="Star rating (1 to 5)")
    review_text: Optional[str] = Field(default=None, description="Review text comment")
    created_at: Optional[datetime] = None

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "review_id": "r123456",
                "trip_id": "64f8a9e102f4a56c7d8e9f55",
                "user": {
                    "user_id": "64f8a9e102f4a56c7d8e9f02",
                    "full_name": "Ben Angler",
                    "username": "@ben_angler",
                    "profile_picture": "https://s3.amazonaws.com/profile2.jpg"
                },
                "rating": 5.0,
                "review_text": "Awesome fishing trip! Great boat, smooth organization.",
                "created_at": "2026-08-21T10:00:00Z"
            }
        }
    )


class TripReviewListResponse(BaseModel):
    items: List[TripReviewResponse] = Field(default_factory=list, description="Paginated list of trip reviews")
    total: int = Field(0, description="Total review count")
    average_rating: float = Field(0.0, description="Overall average star rating of trip")
    page: int = Field(1, description="Current page number")
    size: int = Field(10, description="Page size")
    offset: int = Field(0, description="Pagination offset")
    has_more: bool = Field(False, description="Whether more reviews exist")


class TripJoinStatusUpdateRequest(BaseModel):
    status: JoinRequestStatus = Field(..., description="Action: accepted or declined")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "accepted"
            }
        }
    )


class TripListResponse(BaseModel):
    items: List[TripResponse] = Field(default_factory=list, description="Paginated list of trips")
    total: int = Field(0, description="Total trip count")
    page: int = Field(1, description="Current page number")
    size: int = Field(10, description="Page size")
    offset: int = Field(0, description="Pagination offset")
    has_more: bool = Field(False, description="Whether more trips exist on subsequent pages")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "items": [],
                "total": 0,
                "page": 1,
                "size": 10,
                "offset": 0,
                "has_more": False
            }
        }
    )


class TripDeleteRequest(BaseModel):
    reason: Optional[str] = Field(None, max_length=500, description="Optional cancellation reason explaining why the owner is deleting the trip")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "reason": "Adverse weather conditions and stormy waters."
            }
        }
    )

