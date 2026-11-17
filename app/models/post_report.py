from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field


class PostReportModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    post_id: str = Field(..., description="ID of reported community post")
    reporter_user_id: str = Field(..., description="User ID of the reporter")
    post_owner_id: str = Field(..., description="User ID of the post author")
    reason: str = Field(..., description="Reason for report (e.g. Inappropriate Content, Spam, Unsafe Content, False Information, Harassment or Bullying)")
    description: Optional[str] = Field(default=None, description="Optional detailed explanation")
    status: str = Field(default="pending", description="Status of report: pending, resolved, dismissed")
    action_taken: Optional[str] = Field(default=None, description="Moderation action taken by admin")
    resolved_at: Optional[datetime] = Field(default=None, description="Timestamp when report was resolved")
    resolved_by_admin_id: Optional[str] = Field(default=None, description="Admin user ID who resolved report")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
