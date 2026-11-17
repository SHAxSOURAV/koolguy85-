from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator


class AdminProfileResponse(BaseModel):
    id: str = Field(..., description="Unique Admin User ID")
    email: str = Field(..., description="Admin Email Address (e.g. robert@canalotto.com)")
    full_name: str = Field(..., description="Admin Full Name (e.g. Roberts Junior)")
    username: Optional[str] = Field(None, description="Admin username handler (e.g. @roberts_junior)")
    phone_number: Optional[str] = Field(None, description="Contact Phone / WhatsApp (e.g. +1 919 555 0194)")
    profile_picture: Optional[str] = Field(None, description="AWS S3 profile picture URL or null")
    initials: str = Field(..., description="2-letter avatar initials badge (e.g. 'RJ')")
    role: str = Field("Admin", description="User Role (Admin)")
    created_at: datetime = Field(..., description="Account creation timestamp")
    updated_at: datetime = Field(..., description="Last profile update timestamp")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "6a8c0643f0d0c6f5e9839d01",
                "email": "robert@canalotto.com",
                "full_name": "Roberts Junior",
                "username": "@roberts_junior",
                "phone_number": "+1 919 555 0194",
                "profile_picture": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/profile.jpg",
                "initials": "RJ",
                "role": "Admin",
                "created_at": "2025-07-13T10:00:00Z",
                "updated_at": "2025-07-13T10:00:00Z"
            }
        }
    )


class UpdateAdminProfileJsonRequest(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=80, description="Full Name (e.g. Roberts Junior)")
    phone_number: Optional[str] = Field(None, max_length=30, description="Contact Phone / WhatsApp (e.g. +1 919 555 0194)")
    email: Optional[str] = Field(None, description="Admin email address")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "full_name": "Roberts Junior",
                "phone_number": "+1 919 555 0194",
                "email": "robert@canalotto.com"
            }
        }
    )


class UpdateAdminPasswordRequest(BaseModel):
    current_password: str = Field(
        ...,
        min_length=6,
        description="Current account password for verification",
    )
    new_password: str = Field(
        ...,
        min_length=8,
        description="New password (minimum 8 characters)",
    )
    confirm_password: str = Field(
        ...,
        min_length=8,
        description="Must match new_password exactly",
    )

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, v: str, info) -> str:
        if "new_password" in info.data and v != info.data["new_password"]:
            raise ValueError("confirm_password does not match new_password.")
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "current_password": "Secure123@",
                "new_password": "NewSecurePassword123!",
                "confirm_password": "NewSecurePassword123!"
            }
        }
    )


class AdminProfileMessageResponse(BaseModel):
    message: str = Field(..., description="Result message")
    profile: Optional[AdminProfileResponse] = Field(None, description="Updated profile object")
