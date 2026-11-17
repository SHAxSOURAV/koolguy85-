from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field
from app.models.verification import IDType, VerificationStatus


class UserVerificationSummary(BaseModel):
    user_id: str = Field(..., description="Unique User ID")
    email: Optional[str] = Field(None, description="User registered email address (e.g. angler@example.com)")
    full_name: Optional[str] = Field(None, description="User full name (e.g. Emily Carter)")
    username: Optional[str] = Field(None, description="User handle with @ prefix (e.g. @emilycarter)")
    profile_picture: Optional[str] = Field(None, description="User avatar image S3 URL")
    city: Optional[str] = Field(None, description="User registered city (e.g. Austin)")
    state: Optional[str] = Field(None, description="User registered state / province (e.g. TX)")
    is_blocked: bool = Field(False, description="Whether the user account is currently blocked / banned")
    blocked_reason: Optional[str] = Field(None, description="Reason if the user account is blocked")


class VerificationResponse(BaseModel):
    id: str = Field(..., description="Unique verification request document ID")
    user_id: str = Field(..., description="User ID who submitted the identity documents")
    id_type: IDType = Field(..., description="Type of identity document. Supported values: 'nid', 'passport', 'driving_license'")
    id_front_url: Optional[str] = Field(None, description="S3 URL for front image of identity document (null if purged)")
    id_back_url: Optional[str] = Field(None, description="S3 URL for back image of identity document (if applicable)")
    is_agree_accurate: bool = Field(True, description="User confirmation that the provided document is accurate and legal")
    selfie_url: Optional[str] = Field(None, description="S3 URL for live selfie image with identity document")
    status: VerificationStatus = Field(..., description="Current verification lifecycle status. Supported values: 'draft', 'pending_admin_approval', 'approved', 'rejected'")
    rejection_reason: Optional[str] = Field(None, description="Detailed reason provided by administrator if verification was rejected")
    rejected_at: Optional[datetime] = Field(None, description="Timestamp when verification was rejected by admin")
    files_purged: bool = Field(False, description="Whether document files have been purged from storage")
    files_purged_at: Optional[datetime] = Field(None, description="Timestamp when document files were purged")
    message: Optional[str] = Field(None, description="Optional action or status message")
    is_hidden: bool = Field(False, description="Whether this verification request is hidden from the active admin queue")
    hidden_reason: Optional[str] = Field(None, description="Administrative reason for hiding this verification request")
    user_details: Optional[UserVerificationSummary] = Field(None, description="Populated user account and onboarding profile summary")
    created_at: Optional[datetime] = Field(None, description="Timestamp when verification was created")
    updated_at: Optional[datetime] = Field(None, description="Timestamp when verification was last updated")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "64f8a9e102f4a56c7d8e9f99",
                "user_id": "64f8a9e102f4a56c7d8e9f01",
                "id_type": "nid",
                "id_front_url": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/verifications/front.jpg",
                "id_back_url": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/verifications/back.jpg",
                "is_agree_accurate": True,
                "selfie_url": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/verifications/selfie.jpg",
                "status": "pending_admin_approval",
                "rejection_reason": None,
                "is_hidden": False,
                "hidden_reason": None,
                "user_details": {
                    "user_id": "64f8a9e102f4a56c7d8e9f01",
                    "email": "angler@example.com",
                    "full_name": "Emily Carter",
                    "username": "@emilycarter",
                    "profile_picture": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/profile.jpg",
                    "city": "Austin",
                    "state": "TX",
                    "is_blocked": False,
                    "blocked_reason": None
                },
                "created_at": "2026-08-24T10:00:00Z",
                "updated_at": "2026-08-24T10:05:00Z"
            }
        }
    )


class VerificationStatusUpdateRequest(BaseModel):
    status: VerificationStatus = Field(..., description="New verification status: 'approved' or 'rejected'")
    rejection_reason: Optional[str] = Field(None, description="Mandatory/optional reason if status is 'rejected'")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "approved",
                "rejection_reason": None
            }
        }
    )


class RejectVerificationRequest(BaseModel):
    rejection_reason: str = Field(
        ...,
        min_length=3,
        max_length=500,
        description="Reason for rejecting verification request (e.g. 'Blurry document photo', 'Document is expired', 'Selfie does not match photo on ID')",
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "rejection_reason": "Selfie image is blurry and does not clearly match the photo on the National ID."
            }
        }
    )


class HideVerificationRequest(BaseModel):
    is_hidden: bool = Field(
        default=True,
        description="True to hide verification request from active queue, False to unhide back to active queue",
    )
    reason: Optional[str] = Field(
        None,
        max_length=300,
        description="Optional administrative reason for hiding the verification request",
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "is_hidden": True,
                "reason": "Duplicate submission under manual investigation"
            }
        }
    )


class BanUserFromVerificationRequest(BaseModel):
    reason: str = Field(
        ...,
        min_length=3,
        max_length=500,
        description="Administrative reason for blocking / banning user (e.g. 'Uploaded fraudulent government documents', 'Fake identity attempt')",
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "reason": "Uploaded forged identity documents violating terms of service."
            }
        }
    )


class VerificationListResponse(BaseModel):
    items: List[VerificationResponse] = Field(default_factory=list, description="Paginated list of verification requests")
    total: int = Field(0, description="Total number of verification requests matching query")
    page: int = Field(1, description="Current page number (1-indexed)")
    size: int = Field(10, description="Number of items per page")
    offset: int = Field(0, description="Pagination skip offset")
    has_more: bool = Field(False, description="True if more records exist on subsequent pages")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "items": [],
                "total": 1,
                "page": 1,
                "size": 10,
                "offset": 0,
                "has_more": False
            }
        }
    )


class UserVerificationDetailResponse(BaseModel):
    """
    Schema for single user identity verification lookup in Admin User Details.
    
    Supported status values:
    - 'draft': Initial step submitted without selfie
    - 'pending_admin_approval': Awaiting administrator review
    - 'approved': Verification approved, user is identity verified
    - 'rejected': Verification rejected with reason
    
    Supported id_type values:
    - 'nid': National Identification Card
    - 'passport': International Passport
    - 'driving_license': Driving License
    """
    has_verification: bool = Field(..., description="Whether this user has submitted identity verification")
    user_id: str = Field(..., description="Target user identifier (e.g. 64f8a9e102f4a56c7d8e9f01)")
    is_identity_verified: bool = Field(default=False, description="Whether the user account is currently identity verified in users collection")
    verification: Optional[VerificationResponse] = Field(default=None, description="Complete verification document and uploaded images if submitted, null if not submitted")
    message: Optional[str] = Field(default=None, description="Human-readable summary of verification status")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "has_verification": True,
                "user_id": "64f8a9e102f4a56c7d8e9f01",
                "is_identity_verified": False,
                "verification": {
                    "id": "64f8a9e102f4a56c7d8e9f99",
                    "user_id": "64f8a9e102f4a56c7d8e9f01",
                    "id_type": "nid",
                    "id_front_url": "https://example.com/verifications/front.jpg",
                    "id_back_url": "https://example.com/verifications/back.jpg",
                    "is_agree_accurate": True,
                    "selfie_url": "https://example.com/verifications/selfie.jpg",
                    "status": "pending_admin_approval",
                    "rejection_reason": None,
                    "is_hidden": False,
                    "hidden_reason": None,
                    "user_details": {
                        "user_id": "64f8a9e102f4a56c7d8e9f01",
                        "email": "angler@example.com",
                        "full_name": "Emily Carter",
                        "username": "@emilycarter",
                        "profile_picture": "https://example.com/profile.jpg",
                        "city": "Austin",
                        "state": "TX",
                        "is_blocked": False,
                        "blocked_reason": None
                    },
                    "created_at": "2026-08-24T10:00:00Z",
                    "updated_at": "2026-08-24T10:05:00Z"
                },
                "message": "User verification data retrieved successfully."
            }
        }
    )

