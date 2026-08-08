from fastapi import APIRouter
from app.api.v1.endpoints import (
    admin_cms,
    admin_notification,
    admin_verification,
    auth,
    buddy,
    fish_id,
    map,
    message,
    notification,
    post,
    trip,
    user_community,
    user_details,
    user_profile_flow,
    verification,
    websocket,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(user_details.router)
api_router.include_router(user_profile_flow.router)
api_router.include_router(post.router)
api_router.include_router(trip.router)
api_router.include_router(map.router)
api_router.include_router(fish_id.router)
api_router.include_router(user_community.router)
api_router.include_router(buddy.router)
api_router.include_router(verification.router)
api_router.include_router(admin_verification.router)
api_router.include_router(message.router)
api_router.include_router(notification.router)
api_router.include_router(admin_notification.router)
api_router.include_router(admin_cms.router)
api_router.include_router(websocket.router)

