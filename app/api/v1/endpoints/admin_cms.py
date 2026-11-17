from typing import List, Optional
from fastapi import APIRouter, Depends, Query, Request, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.api.v1.endpoints.auth import get_current_admin_user
from app.schemas.auth import MessageResponse
from app.schemas.cms import (
    FAQCreateRequest,
    FAQItemResponse,
    FAQUpdateRequest,
    LegalCompanyInfoResponse,
    LegalCompanyInfoUpdateRequest,
    PrivacyPolicyResponse,
    PrivacyPolicyUpdateRequest,
    SupportTicketItemResponse,
    SupportTicketListResponse,
    SupportTicketReplyRequest,
    TermsAndConditionsResponse,
    TermsAndConditionsUpdateRequest,
)
from app.services.cms_service import cms_service

router = APIRouter(prefix="/admin/cms", tags=["Admin CMS & Content Management"])


# --- Terms & Conditions Management ---

@router.get(
    "/terms-and-conditions",
    response_model=TermsAndConditionsResponse,
    summary="Get Terms & Conditions (Admin)",
    description="Retrieve current Terms & Conditions document.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def admin_get_terms(
    request: Request,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await cms_service.get_terms_and_conditions(db)
    return TermsAndConditionsResponse(**result)


@router.put(
    "/terms-and-conditions",
    response_model=TermsAndConditionsResponse,
    summary="Update Terms & Conditions (Admin)",
    description="Update Terms & Conditions document content, title, and last_updated date.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def admin_update_terms(
    request: Request,
    payload: TermsAndConditionsUpdateRequest,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await cms_service.update_terms_and_conditions(db=db, payload=payload)
    return TermsAndConditionsResponse(**result)


# --- Privacy Policy Management ---

@router.get(
    "/privacy-policy",
    response_model=PrivacyPolicyResponse,
    summary="Get Privacy Policy (Admin)",
    description="Retrieve current Privacy Policy document.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def admin_get_privacy(
    request: Request,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await cms_service.get_privacy_policy(db)
    return PrivacyPolicyResponse(**result)


@router.put(
    "/privacy-policy",
    response_model=PrivacyPolicyResponse,
    summary="Update Privacy Policy (Admin)",
    description="Update Privacy Policy document content, title, and last_updated date.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def admin_update_privacy(
    request: Request,
    payload: PrivacyPolicyUpdateRequest,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await cms_service.update_privacy_policy(db=db, payload=payload)
    return PrivacyPolicyResponse(**result)


# --- Legal & Company Info Management ---

@router.get(
    "/legal-company-info",
    response_model=LegalCompanyInfoResponse,
    summary="Get Legal & Company Info (Admin)",
    description="Retrieve current Legal & Company Info fields.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def admin_get_legal_info(
    request: Request,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await cms_service.get_legal_company_info(db)
    return LegalCompanyInfoResponse(**result)


@router.put(
    "/legal-company-info",
    response_model=LegalCompanyInfoResponse,
    summary="Update Legal & Company Info (Admin)",
    description="Update company_name, business_type, registered_address, jurisdiction, contact_email, or official_website.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def admin_update_legal_info(
    request: Request,
    payload: LegalCompanyInfoUpdateRequest,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await cms_service.update_legal_company_info(db=db, payload=payload)
    return LegalCompanyInfoResponse(**result)


# --- FAQs Management ---

@router.get(
    "/faqs",
    response_model=List[FAQItemResponse],
    summary="Get All FAQs (Admin)",
    description="Retrieve list of all FAQs sorted by order.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def admin_get_faqs(
    request: Request,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await cms_service.get_all_faqs(db)
    return [FAQItemResponse(**item) for item in result]


@router.post(
    "/faqs",
    response_model=FAQItemResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create FAQ (Admin)",
    description="Create a new FAQ item.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def admin_create_faq(
    request: Request,
    payload: FAQCreateRequest,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await cms_service.create_faq(db=db, payload=payload)
    return FAQItemResponse(**result)


@router.put(
    "/faqs/{faq_id}",
    response_model=FAQItemResponse,
    summary="Update FAQ (Admin)",
    description="Update an existing FAQ question, answer, or sort order.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def admin_update_faq(
    request: Request,
    faq_id: str,
    payload: FAQUpdateRequest,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await cms_service.update_faq(db=db, faq_id=faq_id, payload=payload)
    return FAQItemResponse(**result)


@router.delete(
    "/faqs/{faq_id}",
    response_model=MessageResponse,
    summary="Delete FAQ (Admin)",
    description="Delete an FAQ item by faq_id.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def admin_delete_faq(
    request: Request,
    faq_id: str,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await cms_service.delete_faq(db=db, faq_id=faq_id)
    return MessageResponse(message=result["message"])


# --- Support Tickets Management ---

@router.get(
    "/support-tickets",
    response_model=SupportTicketListResponse,
    summary="Get User Support Tickets (Admin)",
    description="Retrieve paginated list of user submitted Help & Support contact messages.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def admin_get_support_tickets(
    request: Request,
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Items per page"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await cms_service.get_support_tickets(
        db=db,
        page=page,
        size=size,
        offset=offset,
    )
    return SupportTicketListResponse(**result)


@router.post(
    "/support-tickets/{ticket_id}/reply",
    response_model=SupportTicketItemResponse,
    summary="Reply to User Support Ticket (Admin)",
    description="Admin submits a response to a user support ticket and updates status.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def admin_reply_support_ticket(
    request: Request,
    ticket_id: str,
    payload: SupportTicketReplyRequest,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await cms_service.reply_support_ticket(db=db, ticket_id=ticket_id, payload=payload)
    return SupportTicketItemResponse(**result)
