from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class RevenueCatWebhookEventModel(BaseModel):
    """
    Persisted record of received RevenueCat webhook events.
    Enforces idempotency so identical event IDs sent by RevenueCat retries are never double-processed.
    """
    id: Optional[str] = Field(default=None, alias="_id")
    event_id: str = Field(..., description="Unique event identifier from RevenueCat event.id")
    event_type: str = Field(..., description="RevenueCat event type (e.g. INITIAL_PURCHASE, RENEWAL, EXPIRATION)")
    app_user_id: str = Field(..., description="RevenueCat customer app_user_id (matches user _id)")
    product_id: Optional[str] = Field(default=None, description="App Store or Google Play product ID")
    entitlement_id: Optional[str] = Field(default=None, description="Primary entitlement ID")
    entitlement_ids: List[str] = Field(default_factory=list, description="All active entitlement IDs in event")
    environment: Optional[str] = Field(default=None, description="SANDBOX or PRODUCTION")
    payload: Dict[str, Any] = Field(default_factory=dict, description="Full raw JSON payload from RevenueCat")
    processed: bool = Field(default=False, description="Whether event was successfully processed")
    processing_error: Optional[str] = Field(default=None, description="Error message if processing failed")
    event_timestamp_ms: Optional[int] = Field(default=None, description="Original event timestamp in milliseconds")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SubscriptionAuditLogModel(BaseModel):
    """
    Audit log of all subscription transitions for a user:
    Tracks whether change came from webhook, client sync, or admin manual grant.
    """
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str = Field(..., description="User ID (string representation of ObjectId)")
    source: str = Field(..., description="Source of action: 'webhook', 'client_sync', 'admin_grant', 'admin_revoke'")
    previous_status: Optional[str] = None
    new_status: str
    is_active: bool
    tier: Optional[str] = None
    period_type: Optional[str] = None
    expires_at: Optional[datetime] = None
    reason: Optional[str] = None
    actor_id: Optional[str] = Field(default=None, description="Admin user ID if manually changed by admin")
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
