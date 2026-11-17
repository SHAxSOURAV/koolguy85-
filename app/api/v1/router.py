from fastapi import APIRouter, Depends
from app.core.dependencies import get_request_timezone
from app.core.subscription_deps import require_active_subscription
from app.api.v1.endpoints import (
    admin_cms,
    admin_dashboard,
    admin_marine,
    admin_notification,
    admin_profile,
    admin_subscription,
    admin_verification,
    advertisement,
    auth,
    buddy,
    fish_id,
    map,
    marine,
    message,
    navigation,
    notification,
    post,
    post_report,
    subscription,
    track,
    trip,
    user_community,
    user_details,
    user_profile_flow,
    verification,
    websocket,
)


def get_api_router(server_mode: str = "all") -> APIRouter:
    """
    Constructs and returns the APIRouter for the specified server mode:
    - 'user': Exposes only User/Mobile app endpoints (port 7777). Admin routes are hidden.
    - 'admin': Exposes only Admin Dashboard & Management endpoints (port 7778).
    - 'all': Exposes all endpoints (port 7776).
    """
    mode = (server_mode or "all").strip().lower()
    api_router = APIRouter(dependencies=[Depends(get_request_timezone)])

    if mode == "user":
        # Unrestricted User & Auth Endpoints (Signup, Login, OTP, Onboarding, Subscription Purchase/Sync)
        api_router.include_router(auth.user_router)
        api_router.include_router(user_details.router)
        api_router.include_router(user_profile_flow.router)
        api_router.include_router(verification.router)
        api_router.include_router(notification.router)
        api_router.include_router(websocket.user_router)
        api_router.include_router(subscription.router)

        # Protected Core Feature Endpoints (Strictly require active subscription or 14-day free trial)
        api_router.include_router(post.router, dependencies=[Depends(require_active_subscription)])
        api_router.include_router(post_report.user_router, dependencies=[Depends(require_active_subscription)])
        api_router.include_router(advertisement.user_router, dependencies=[Depends(require_active_subscription)])
        api_router.include_router(trip.router, dependencies=[Depends(require_active_subscription)])
        api_router.include_router(map.router, dependencies=[Depends(require_active_subscription)])
        api_router.include_router(marine.router, dependencies=[Depends(require_active_subscription)])
        api_router.include_router(navigation.router, dependencies=[Depends(require_active_subscription)])
        api_router.include_router(fish_id.router, dependencies=[Depends(require_active_subscription)])
        api_router.include_router(user_community.router, dependencies=[Depends(require_active_subscription)])
        api_router.include_router(buddy.router, dependencies=[Depends(require_active_subscription)])
        api_router.include_router(message.router, dependencies=[Depends(require_active_subscription)])
        api_router.include_router(track.router, dependencies=[Depends(require_active_subscription)])

    elif mode == "admin":
        api_router.include_router(auth.admin_router)
        api_router.include_router(admin_dashboard.router)
        api_router.include_router(admin_profile.admin_router)
        api_router.include_router(admin_verification.router)
        api_router.include_router(admin_notification.router)
        api_router.include_router(admin_cms.router)
        api_router.include_router(post_report.admin_router)
        api_router.include_router(advertisement.admin_router)
        api_router.include_router(admin_marine.admin_router)
        api_router.include_router(admin_subscription.admin_router)
        api_router.include_router(websocket.admin_router)

    else:  # "all"
        # Auth & Subscription
        api_router.include_router(auth.router)
        api_router.include_router(subscription.router)
        api_router.include_router(admin_subscription.admin_router)

        # Admin Sections
        api_router.include_router(admin_dashboard.router)
        api_router.include_router(admin_profile.router)
        api_router.include_router(admin_verification.router)
        api_router.include_router(admin_notification.router)
        api_router.include_router(admin_cms.router)
        api_router.include_router(admin_marine.router)

        # Unrestricted User & Onboarding
        api_router.include_router(user_details.router)
        api_router.include_router(user_profile_flow.router)
        api_router.include_router(verification.router)
        api_router.include_router(notification.router)
        api_router.include_router(websocket.router)

        # Protected Core Feature Endpoints (Strictly require active subscription or 14-day free trial)
        api_router.include_router(post.router, dependencies=[Depends(require_active_subscription)])
        api_router.include_router(post_report.router, dependencies=[Depends(require_active_subscription)])
        api_router.include_router(advertisement.router, dependencies=[Depends(require_active_subscription)])
        api_router.include_router(trip.router, dependencies=[Depends(require_active_subscription)])
        api_router.include_router(map.router, dependencies=[Depends(require_active_subscription)])
        api_router.include_router(marine.router, dependencies=[Depends(require_active_subscription)])
        api_router.include_router(navigation.router, dependencies=[Depends(require_active_subscription)])
        api_router.include_router(fish_id.router, dependencies=[Depends(require_active_subscription)])
        api_router.include_router(user_community.router, dependencies=[Depends(require_active_subscription)])
        api_router.include_router(buddy.router, dependencies=[Depends(require_active_subscription)])
        api_router.include_router(message.router, dependencies=[Depends(require_active_subscription)])
        api_router.include_router(track.router, dependencies=[Depends(require_active_subscription)])

    return api_router


# Default combined router for backward compatibility and tests
api_router = get_api_router("all")
