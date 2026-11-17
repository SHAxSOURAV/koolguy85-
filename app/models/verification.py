import enum
from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field


class IDType(str, enum.Enum):
    NID = "nid"
    PASSPORT = "passport"
    DRIVING_LICENSE = "driving_license"


class VerificationStatus(str, enum.Enum):
    DRAFT = "draft"
    PENDING_ADMIN_APPROVAL = "pending_admin_approval"
    APPROVED = "approved"
    REJECTED = "rejected"


class VerificationRequestModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str = Field(..., description="User ID submitting the verification")
    id_type: IDType = Field(..., description="Type of identity document (nid, passport, driving_license)")
    id_front_url: Optional[str] = Field(default=None, description="Optional S3 URL for front side of identity document (null if purged)")
    id_back_url: Optional[str] = Field(default=None, description="Optional S3 URL for back side of identity document")
    is_agree_accurate: bool = Field(default=True, description="User confirmation that information provided is accurate")
    selfie_url: Optional[str] = Field(default=None, description="Optional S3 URL for selfie image with ID")
    status: VerificationStatus = Field(default=VerificationStatus.DRAFT, description="Current verification request status (draft, pending_admin_approval, approved, rejected)")
    rejection_reason: Optional[str] = Field(default=None, description="Optional admin rejection reason")
    rejected_at: Optional[datetime] = Field(default=None, description="Timestamp when verification was rejected by admin")
    files_purged: bool = Field(default=False, description="Whether NID/document files have been purged from storage")
    files_purged_at: Optional[datetime] = Field(default=None, description="Timestamp when document files were purged")
    is_hidden: bool = Field(default=False, description="Whether this verification request is hidden from the main admin queue")
    hidden_reason: Optional[str] = Field(default=None, description="Administrative reason for hiding verification")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
