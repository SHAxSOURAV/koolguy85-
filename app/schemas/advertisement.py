from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class AdvertisementItemResponse(BaseModel):
    id: str = Field(..., description="Unique advertisement document ID")
    serial_no: str = Field(..., description="2-digit serial index string (e.g. '01', '02')")
    title: Optional[str] = Field(None, description="Campaign title or description")
    banner_url: str = Field(..., description="AWS S3 banner image URL")
    redirect_url: str = Field(..., description="Destination / landing page URL")
    start_date: datetime = Field(..., description="Campaign start date")
    end_date: datetime = Field(..., description="Campaign end date")
    schedule: str = Field(..., description="Formatted schedule date string (e.g. 'Jul 13, 2025' or 'Jul 13, 2025 - Aug 13, 2025')")
    status: str = Field(..., description="Campaign status: 'Active', 'Scheduled', 'Expired', 'Paused'")
    is_active: bool = Field(True, description="Whether advertisement is enabled")
    impressions_count: int = Field(0, description="Number of times banner was viewed")
    clicks_count: int = Field(0, description="Number of times banner was clicked")
    created_at: datetime = Field(..., description="Creation timestamp")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "6a8e0189a0b1c2d3e4f50607",
                "serial_no": "01",
                "title": "Summer Fishing Gear Sale",
                "banner_url": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/ads/banner_1.jpg",
                "redirect_url": "https://example.com/summer-sale",
                "start_date": "2025-07-13T00:00:00Z",
                "end_date": "2025-08-13T23:59:59Z",
                "schedule": "Jul 13, 2025 - Aug 13, 2025",
                "status": "Active",
                "is_active": True,
                "impressions_count": 1420,
                "clicks_count": 89,
                "created_at": "2025-07-13T10:00:00Z"
            }
        }
    )


class AdvertisementListResponse(BaseModel):
    items: List[AdvertisementItemResponse] = Field(default_factory=list, description="Paginated advertisement records")
    total: int = Field(0, description="Total matching advertisements count")
    page: int = Field(1, description="Current page number")
    size: int = Field(10, description="Items per page")
    offset: int = Field(0, description="Pagination skip offset")
    has_more: bool = Field(False, description="True if more records exist")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "items": [],
                "total": 9,
                "page": 1,
                "size": 10,
                "offset": 0,
                "has_more": False
            }
        }
    )


class AdvertisementClickEventSummary(BaseModel):
    id: str = Field(..., description="Click event ID")
    user_id: Optional[str] = Field(None, description="User ID who clicked if registered")
    user_name: Optional[str] = Field(None, description="User display name")
    user_avatar: Optional[str] = Field(None, description="User avatar URL")
    ip_address: Optional[str] = Field(None, description="Masked IP address")
    clicked_at: datetime = Field(..., description="Timestamp of click")


class AdvertisementCreatorSummary(BaseModel):
    admin_id: str = Field(..., description="Admin User ID")
    email: Optional[str] = Field(None, description="Admin email")
    full_name: Optional[str] = Field(None, description="Admin display name")


class AdvertisementDetailResponse(BaseModel):
    id: str = Field(..., description="Unique advertisement document ID")
    serial_no: str = Field(..., description="2-digit serial index string (e.g. '01', '02')")
    title: Optional[str] = Field(None, description="Campaign title or description")
    banner_url: str = Field(..., description="AWS S3 banner image URL")
    redirect_url: str = Field(..., description="Destination / landing page URL")
    start_date: datetime = Field(..., description="Campaign start date")
    end_date: datetime = Field(..., description="Campaign end date")
    schedule: str = Field(..., description="Formatted schedule date string (e.g. 'Jul 13, 2025 - Aug 13, 2025')")
    status: str = Field(..., description="Campaign status: 'Active', 'Scheduled', 'Expired', 'Paused'")
    is_active: bool = Field(True, description="Whether advertisement is enabled")
    impressions_count: int = Field(0, description="Total number of times banner was viewed")
    clicks_count: int = Field(0, description="Total number of times banner was clicked")
    unique_clicks_count: int = Field(0, description="Number of distinct users / IPs who clicked")
    ctr: float = Field(0.0, description="Click-Through Rate (CTR) percentage (e.g. 6.27)")
    ctr_display: str = Field("0.00%", description="Formatted CTR string (e.g. '6.27%')")
    days_total: int = Field(0, description="Total campaign duration in days")
    days_elapsed: int = Field(0, description="Days elapsed since campaign start")
    days_remaining: int = Field(0, description="Days remaining until campaign ends")
    created_by_admin: Optional[AdvertisementCreatorSummary] = Field(None, description="Admin who published this campaign")
    recent_clicks: List[AdvertisementClickEventSummary] = Field(default_factory=list, description="Recent click event history")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "6a8e0189a0b1c2d3e4f50607",
                "serial_no": "01",
                "title": "Summer Fishing Gear Sale",
                "banner_url": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/ads/banner_1.jpg",
                "redirect_url": "https://example.com/summer-sale",
                "start_date": "2025-07-13T00:00:00Z",
                "end_date": "2025-08-13T23:59:59Z",
                "schedule": "Jul 13, 2025 - Aug 13, 2025",
                "status": "Active",
                "is_active": True,
                "impressions_count": 1420,
                "clicks_count": 89,
                "unique_clicks_count": 76,
                "ctr": 6.27,
                "ctr_display": "6.27%",
                "days_total": 31,
                "days_elapsed": 12,
                "days_remaining": 19,
                "created_by_admin": {
                    "admin_id": "6a8e0189a0b1c2d3e4f50601",
                    "email": "admin@example.com",
                    "full_name": "Admin Team"
                },
                "recent_clicks": [],
                "created_at": "2025-07-13T10:00:00Z",
                "updated_at": "2025-07-13T10:00:00Z"
            }
        }
    )


class UpdateAdvertisementJsonRequest(BaseModel):
    title: Optional[str] = Field(None, max_length=150, description="Campaign title or description")
    redirect_url: Optional[str] = Field(None, description="Destination URL (e.g. https://example.com)")
    start_date: Optional[datetime] = Field(None, description="Campaign start date")
    end_date: Optional[datetime] = Field(None, description="Campaign end date")
    is_active: Optional[bool] = Field(None, description="Enable or disable advertisement")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "Updated Summer Gear Promo",
                "redirect_url": "https://example.com/gear-deal",
                "start_date": "2025-07-15T00:00:00Z",
                "end_date": "2025-08-20T23:59:59Z",
                "is_active": True
            }
        }
    )


class FeedAdvertisementItem(BaseModel):
    id: str = Field(..., description="Advertisement ID")
    title: Optional[str] = Field(None, description="Campaign title")
    banner_url: str = Field(..., description="Ad banner image URL")
    redirect_url: str = Field(..., description="Target click URL")
    is_sponsored: bool = Field(True, description="Sponsored indicator")
    is_advertisement: bool = Field(True, description="Advertisement flag for client layout rendering")
    insert_after_post_index: Optional[int] = Field(None, description="Feed item milestone index after which this ad should be rendered (e.g. 12, 24, 36)")
    insert_after_slice_index: Optional[int] = Field(None, description="Local batch index within the returned items slice after which this ad should be rendered (e.g. 2)")

