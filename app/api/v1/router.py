from fastapi import APIRouter
from app.api.v1.endpoints import google_oauth, assistant

api_router = APIRouter()

# Include the Google OAuth endpoints router
api_router.include_router(
    google_oauth.router,
    prefix="/google/oauth",
    tags=["Google OAuth & Gmail Sync"]
)

# Include the Conversational Assistant endpoints router
api_router.include_router(
    assistant.router,
    prefix="/assistant",
    tags=["Conversational Assistant"]
)
