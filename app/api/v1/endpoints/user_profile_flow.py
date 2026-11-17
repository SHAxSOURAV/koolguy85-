from typing import Optional
from fastapi import APIRouter, Depends, Query, Request, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.api.v1.endpoints.auth import get_current_user, get_optional_current_user
from app.schemas.auth import MessageResponse
from app.schemas.cms import (
    ContactSupportRequest,
    HelpAndSupportResponse,
    LegalCompanyInfoResponse,
    PrivacyPolicyResponse,
    SupportTicketListResponse,
    TermsAndConditionsResponse,
)
from app.schemas.user_profile_flow import (
    UserPostListResponse,
    UserProfileViewCountResponse,
    UserUnreadMessagesResponse,
    UserUnreadNotificationsResponse,
)
from app.services.cms_service import cms_service
from app.services.user_profile_flow_service import user_profile_flow_service

router = APIRouter(prefix="/profile", tags=["User Profile Flow"])


@router.get(
    "/unread-messages-count",
    response_model=UserUnreadMessagesResponse,
    summary="Get Current User Unread Messages Count",
    description=(
        "Retrieve the total count of unread incoming private messages and distinct unread conversations "
        "for the currently authenticated user.\n\n"
        "### Notes & Field Specifications:\n"
        "- **`have_unread_messages`** (`bool`): `true` if there are one or more unread messages (`unread_message_count > 0`), otherwise `false`.\n"
        "- **`unread_message_count`** (`int`): Total count of unread incoming private messages received by the user where `status != 'seen'` and not deleted.\n"
        "- **`unread_conversations_count`** (`int`): Total number of distinct active chats/senders with pending unread messages.\n"
    ),
)
@router.get(
    "/unread-messages",
    response_model=UserUnreadMessagesResponse,
    include_in_schema=False,
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_my_unread_messages_count(
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await user_profile_flow_service.get_unread_messages_count(db=db, user=current_user)
    return UserUnreadMessagesResponse(**result)


@router.get(
    "/unread-notifications-count",
    response_model=UserUnreadNotificationsResponse,
    summary="Get Current User Unread Notifications Count",
    description=(
        "Retrieve the total count of unread in-app bell notifications for the currently authenticated user.\n\n"
        "### Notes & Field Specifications:\n"
        "- **`have_unread_notifications`** (`bool`): `true` if there are one or more unread notifications (`unread_notification_count > 0`), otherwise `false`.\n"
        "- **`unread_notification_count`** (`int`): Total count of unread notifications in the user's notification bell (`is_read == false` in `user_notifications`). Non-negative integer (minimum 0).\n\n"
        "### Supported Notification Types Counted:\n"
        "- `FOLLOW`: New follower alerts\n"
        "- `MESSAGE`: New direct message alerts\n"
        "- `TRIP_REVIEW_PROMPT`: Review prompt for completed fishing trips\n"
        "- `SYSTEM`: System alerts, trip join requests, proximity marine warnings\n"
        "- `REACTION`: Post/comment reaction alerts\n"
        "- `COMMENT`: Post comment/reply alerts\n"
        "- `SUPPORT_TICKET`: Help & support ticket reply alerts\n"
    ),
)
@router.get(
    "/unread-notifications",
    response_model=UserUnreadNotificationsResponse,
    include_in_schema=False,
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_my_unread_notifications_count(
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await user_profile_flow_service.get_unread_notifications_count(db=db, user=current_user)
    return UserUnreadNotificationsResponse(**result)


@router.get(
    "/user-profile-view-count",
    response_model=UserProfileViewCountResponse,
    summary="Get User Profile Stats & Counters",
    description="Retrieve user profile details including username, full_name, profile_picture, followers_count, total_post_count, and total_reaction_count.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_user_profile_view_count(
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await user_profile_flow_service.get_user_profile_view_count(db=db, user=current_user)
    return UserProfileViewCountResponse(**result)


@router.get(
    "/posts",
    response_model=UserPostListResponse,
    summary="Get User Posts (Paginated)",
    description="Retrieve paginated list of all posts created by the current user with reaction_count, top_3_reactions, comment_count, and share_count.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_user_posts(
    request: Request,
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Items per page"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await user_profile_flow_service.get_user_posts(
        db=db,
        user=current_user,
        page=page,
        size=size,
        offset=offset,
    )
    return UserPostListResponse(**result)


# --- Public CMS Pages ---

@router.get(
    "/terms-and-conditions",
    response_model=TermsAndConditionsResponse,
    summary="Get Terms & Conditions Page",
    description="Retrieve Terms & Conditions title, last_updated date, and full content.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_terms_and_conditions(
    request: Request,
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await cms_service.get_terms_and_conditions(db)
    return TermsAndConditionsResponse(**result)


@router.get(
    "/privacy-policy",
    response_model=PrivacyPolicyResponse,
    summary="Get Privacy Policy Page",
    description="Retrieve Privacy Policy title, last_updated date, and full content.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_privacy_policy(
    request: Request,
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await cms_service.get_privacy_policy(db)
    return PrivacyPolicyResponse(**result)


@router.get(
    "/legal-company-info",
    response_model=LegalCompanyInfoResponse,
    summary="Get Legal & Company Info Page",
    description="Retrieve Legal & Company Information including company_name, business_type, registered_address, jurisdiction, contact_email, and official_website.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_legal_company_info(
    request: Request,
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await cms_service.get_legal_company_info(db)
    return LegalCompanyInfoResponse(**result)


@router.get(
    "/help-and-support",
    response_model=HelpAndSupportResponse,
    summary="Get Help & Support Page",
    description="Retrieve list of Frequently Asked Questions (FAQs) and support contact details.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_help_and_support(
    request: Request,
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await cms_service.get_help_and_support(db)
    return HelpAndSupportResponse(**result)


@router.post(
    "/help-and-support/contact",
    response_model=MessageResponse,
    summary="Submit Contact Support Message",
    description="Submit a support inquiry or report an issue.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def submit_contact_support(
    request: Request,
    payload: ContactSupportRequest,
    current_user: Optional[dict] = Depends(get_optional_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await cms_service.create_support_ticket(db=db, user=current_user, payload=payload)
    return MessageResponse(message=result["message"])


@router.get(
    "/help-and-support/my-tickets",
    response_model=SupportTicketListResponse,
    summary="Get My Support Tickets & Admin Replies",
    description="Retrieve paginated list of user submitted Help & Support tickets along with admin replies.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_my_support_tickets(
    request: Request,
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Items per page"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await cms_service.get_user_support_tickets(
        db=db,
        user=current_user,
        page=page,
        size=size,
        offset=offset,
    )
    return SupportTicketListResponse(**result)


from app.schemas.review import UserProfileReviewsResponse
from app.services.review_service import review_service


@router.get(
    "/reviews",
    response_model=UserProfileReviewsResponse,
    summary="Get My Profile Reviews (Host & Buddy Summary)",
    description=(
        "Retrieve reviews received by the currently authenticated user with separate metrics "
        "for **Trip Host** vs **Fishing Buddy**.\n\n"
        "**Filter Options**:\n"
        "- `review_type`: `all` (default), `host` (reviews received as host), or `buddy` (reviews received as participant)."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_my_profile_reviews(
    request: Request,
    review_type: Optional[str] = Query("all", description="Review type filter: 'all', 'host', or 'buddy'"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Page size"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    current_user_id = str(current_user["_id"])
    result = await review_service.get_user_profile_reviews(
        db=db,
        target_user_id=current_user_id,
        page=page,
        size=size,
        offset=offset,
        review_type=review_type,
    )
    return UserProfileReviewsResponse(**result)

