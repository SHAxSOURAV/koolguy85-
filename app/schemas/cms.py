from datetime import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


# --- Document Schemas ---

class TermsAndConditionsResponse(BaseModel):
    title: str = "Terms & Conditions"
    last_updated: str = "14 March 2026"
    content: str

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "Terms & Conditions",
                "last_updated": "14 March 2026",
                "content": "By accessing or using Marine Social Navigation, you agree to comply with..."
            }
        }
    )


class TermsAndConditionsUpdateRequest(BaseModel):
    title: Optional[str] = Field(None, description="Title of Terms & Conditions page")
    last_updated: Optional[str] = Field(None, description="Last updated date string (e.g. '14 March 2026')")
    content: str = Field(..., min_length=10, description="Full text/markdown content for Terms & Conditions")


class PrivacyPolicyResponse(BaseModel):
    title: str = "Privacy Policy"
    last_updated: str = "14 March 2026"
    content: str

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "Privacy Policy",
                "last_updated": "14 March 2026",
                "content": "Your privacy is important to us. This Privacy Policy explains..."
            }
        }
    )


class PrivacyPolicyUpdateRequest(BaseModel):
    title: Optional[str] = Field(None, description="Title of Privacy Policy page")
    last_updated: Optional[str] = Field(None, description="Last updated date string")
    content: str = Field(..., min_length=10, description="Full text/markdown content for Privacy Policy")


class LegalCompanyInfoResponse(BaseModel):
    company_name: str = "Marine Social Navigation"
    business_type: str = "Fishing Community & Social Networking Platform"
    registered_address: str = "To Be Confirmed"
    jurisdiction: str = "To Be Confirmed"
    contact_email: str = "support@example.com"
    official_website: str = "https://www.example.com"

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "company_name": "Marine Social Navigation",
                "business_type": "Fishing Community & Social Networking Platform",
                "registered_address": "To Be Confirmed",
                "jurisdiction": "To Be Confirmed",
                "contact_email": "support@example.com",
                "official_website": "https://www.example.com"
            }
        }
    )


class LegalCompanyInfoUpdateRequest(BaseModel):
    company_name: Optional[str] = Field(None, description="Company name")
    business_type: Optional[str] = Field(None, description="Business type description")
    registered_address: Optional[str] = Field(None, description="Registered business address")
    jurisdiction: Optional[str] = Field(None, description="Legal jurisdiction")
    contact_email: Optional[str] = Field(None, description="Official support contact email")
    official_website: Optional[str] = Field(None, description="Official website URL")


# --- FAQ Schemas ---

class FAQItemResponse(BaseModel):
    id: str
    question: str
    answer: str
    order: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class FAQCreateRequest(BaseModel):
    question: str = Field(..., min_length=3, description="FAQ Question text")
    answer: str = Field(..., min_length=3, description="FAQ Answer text")
    order: int = Field(0, description="Display sort order index")


class FAQUpdateRequest(BaseModel):
    question: Optional[str] = Field(None, min_length=3)
    answer: Optional[str] = Field(None, min_length=3)
    order: Optional[int] = Field(None)


class HelpAndSupportResponse(BaseModel):
    faqs: List[FAQItemResponse] = Field(default_factory=list)
    contact_email: str = "support@example.com"
    official_website: str = "https://www.example.com"


# --- Support Contact Schemas ---

class ContactSupportRequest(BaseModel):
    reason_for_contact: str = Field(..., min_length=3, max_length=200, description="Reason for contact (e.g. Account Issue, Bug Report)")
    description: str = Field(..., min_length=10, max_length=2000, description="Detailed description of issue or inquiry")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "reason_for_contact": "Report Inappropriate Content",
                "description": "I noticed an issue with a post containing offensive text..."
            }
        }
    )


class SupportTicketItemResponse(BaseModel):
    id: str
    user_id: Optional[str] = None
    reason_for_contact: str
    description: str
    status: str = "open"
    admin_reply: Optional[str] = None
    replied_at: Optional[datetime] = None
    created_at: Optional[datetime] = None


class SupportTicketReplyRequest(BaseModel):
    admin_reply: str = Field(..., min_length=1, max_length=2000, description="Admin reply text to user ticket")
    status: str = Field("resolved", description="Updated ticket status: 'replied', 'resolved', or 'closed'")


class SupportTicketListResponse(BaseModel):
    items: List[SupportTicketItemResponse]
    total: int
    page: int
    size: int
    offset: int = 0
    has_more: bool
