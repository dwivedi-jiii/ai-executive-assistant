from fastapi import APIRouter, Depends, HTTPException, status, Cookie
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from typing import Dict, Any

from app.database.session import get_db
from app.repositories.user import UserRepository
from app.services.google_auth import GoogleAuthService
from app.services.gmail import GmailService
from app.core.logger import logger


router = APIRouter()

# Default user configuration for single-user dev environment
DEFAULT_USER_EMAIL = "default_user@assistant.local"


def get_or_create_default_user(db: Session) -> int:
    """
    Utility helper that returns the ID of our default user.
    Creates the user if they do not exist in the database yet.
    """
    user = UserRepository.get_by_email(db, DEFAULT_USER_EMAIL)
    if not user:
        user = UserRepository.create(db, DEFAULT_USER_EMAIL)
        logger.info(f"Created default dev user with ID {user.id}")
    return user.id


@router.get("/login", summary="Redirect to Google OAuth screen")
def login() -> RedirectResponse:
    """
    Generates the Google OAuth 2.0 authorization URL, sets a temporary PKCE verifier cookie,
    and redirects the browser to the consent screen.
    """
    try:
        auth_url, code_verifier = GoogleAuthService.get_authorization_url()
        response = RedirectResponse(url=auth_url)
        # Store code verifier in a secure, local HTTPOnly cookie (expires in 10 minutes)
        response.set_cookie(
            key="oauth_code_verifier",
            value=code_verifier,
            httponly=True,
            max_age=600,
            samesite="lax"
        )
        return response
    except Exception as e:
        logger.error(f"Failed to generate OAuth redirect URL: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not initialize Google authentication flow."
        )


@router.get("/callback", summary="Handle Google OAuth redirect callback")
def callback(
    code: str,
    oauth_code_verifier: str | None = Cookie(None),
    db: Session = Depends(get_db)
) -> Dict[str, str]:
    """
    Receives authorization code from Google, verifies it with the PKCE code_verifier from the cookie,
    exchanges it for tokens, and saves them.
    """
    if not code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Authorization code missing from callback parameters."
        )

    try:
        user_id = get_or_create_default_user(db)
        GoogleAuthService.exchange_code_for_tokens(
            db=db,
            user_id=user_id,
            code=code,
            code_verifier=oauth_code_verifier
        )
        return {
            "status": "success",
            "message": "Google Account linked successfully! You can close this tab and check your logs."
        }
    except Exception as e:
        import traceback
        error_trace = f"OAuth code exchange failed: {str(e)}\n{traceback.format_exc()}"
        logger.error(error_trace)
        
        # Write traceback to a local file so the agent can read it directly
        try:
            with open("oauth_error.txt", "w") as f:
                f.write(error_trace)
        except Exception as log_err:
            logger.error(f"Failed to write trace to file: {str(log_err)}")
            
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to exchange authorization code for access tokens."
        )





@router.get("/status", summary="Check Google connection status")
def status_check(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """
    Checks if the default user has a linked Google account.
    """
    user_id = get_or_create_default_user(db)
    creds = GoogleAuthService.load_user_credentials(db, user_id)
    
    return {
        "user_id": user_id,
        "is_connected": creds is not None
    }


@router.get("/sync", summary="Manually trigger email synchronization")
def sync_emails(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """
    Triggers an immediate sync of the recent 20 emails.
    """
    user_id = get_or_create_default_user(db)
    synced = GmailService.sync_inbox(db=db, user_id=user_id, max_results=20)
    
    return {
        "status": "success",
        "synced_count": len(synced),
        "synced_subjects": [email.subject for email in synced]
    }
