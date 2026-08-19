from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class AdminNotificationResponse(BaseModel):
    id: str
    type: str = "USER_ONBOARDED"
    title: str
    message: str
    user_id: str
    user_details: Optional[Dict[str, Any]] = None
    is_read: bool = False
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "64f8a9e102f4a56c7d8e9f10",
                "type": "USER_ONBOARDED",
                "title": "New User Onboarded",
                "message": "Sadim Hasan (@Sadim3242) has completed onboarding.",
                "user_id": "64f8a9e102f4a56c7d8e9f01",
                "user_details": {
                    "user_id": "64f8a9e102f4a56c7d8e9f01",
                    "full_name": "Sadim Hasan",
                    "username": "@Sadim3242",
                    "city": "Mohakhali",
                    "state": "Dhaka",
                    "experience_label": "intermediate"
                },
                "is_read": False,
                "created_at": "2026-08-02T12:00:00Z",
                "updated_at": "2026-08-02T12:00:00Z"
            }
        }
    )


class AdminNotificationListResponse(BaseModel):
    items: List[AdminNotificationResponse]
    total: int
    page: int
    size: int
    offset: int = 0
    unread_count: int
    has_more: bool

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "items": [],
                "total": 0,
                "page": 1,
                "size": 10,
                "offset": 0,
                "unread_count": 0,
                "has_more": False
            }
        }
    )
