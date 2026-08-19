from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field
from app.models.verification import IDType, VerificationStatus


class UserVerificationSummary(BaseModel):
    user_id: str = Field(..., description="User ID")
    email: Optional[str] = Field(None, description="User email address")
    full_name: Optional[str] = Field(None, description="User full name")
    username: Optional[str] = Field(None, description="User username")
    profile_picture: Optional[str] = Field(None, description="User profile picture URL")
    city: Optional[str] = Field(None, description="User city")
    state: Optional[str] = Field(None, description="User state")


class VerificationResponse(BaseModel):
    id: str = Field(..., description="Unique verification document ID")
    user_id: str = Field(..., description="User ID submitting request")
    id_type: IDType = Field(..., description="Identity document type (nid, passport, driving_license)")
    id_front_url: str = Field(..., description="Front image S3 URL")
    id_back_url: Optional[str] = Field(None, description="Back image S3 URL")
    is_agree_accurate: bool = Field(True, description="Accuracy confirmation")
    selfie_url: Optional[str] = Field(None, description="Selfie image S3 URL attached with ID")
    status: VerificationStatus = Field(..., description="Verification status (draft, pending_admin_approval, approved, rejected)")
    rejection_reason: Optional[str] = Field(None, description="Reason if rejected by admin")
    user_details: Optional[UserVerificationSummary] = Field(None, description="Associated user and onboarding profile summary")
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "64f8a9e102f4a56c7d8e9f99",
                "user_id": "64f8a9e102f4a56c7d8e9f01",
                "id_type": "nid",
                "id_front_url": "https://s3.amazonaws.com/verifications/front.jpg",
                "id_back_url": "https://s3.amazonaws.com/verifications/back.jpg",
                "is_agree_accurate": True,
                "selfie_url": "https://s3.amazonaws.com/verifications/selfie.jpg",
                "status": "pending_admin_approval",
                "rejection_reason": None,
                "user_details": {
                    "user_id": "64f8a9e102f4a56c7d8e9f01",
                    "email": "user@example.com",
                    "full_name": "John Angler",
                    "username": "@johnangler",
                    "profile_picture": "https://s3.amazonaws.com/profile.jpg",
                    "city": "Dallas",
                    "state": "TX"
                },
                "created_at": "2026-08-05T10:00:00Z",
                "updated_at": "2026-08-05T10:05:00Z"
            }
        }
    )


class VerificationStatusUpdateRequest(BaseModel):
    status: VerificationStatus = Field(..., description="New verification status: approved or rejected")
    rejection_reason: Optional[str] = Field(None, description="Optional rejection reason if status is rejected")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "approved",
                "rejection_reason": None
            }
        }
    )


class VerificationListResponse(BaseModel):
    items: List[VerificationResponse] = Field(default_factory=list, description="Paginated list of verification requests")
    total: int = Field(0, description="Total number of verification requests")
    page: int = Field(1, description="Current page number")
    size: int = Field(10, description="Page size")
    offset: int = Field(0, description="Pagination offset")
    has_more: bool = Field(False, description="Whether more items exist on subsequent pages")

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
