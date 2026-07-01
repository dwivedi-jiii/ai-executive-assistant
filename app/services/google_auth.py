from datetime import datetime
from google_auth_oauthlib.flow import Flow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.credential import GoogleCredential
from app.repositories.credential import CredentialRepository


class GoogleAuthService:
    """
    Service class responsible for Google OAuth2 authentication flow.
    Generates auth URLs, exchanges auth codes for tokens, and refreshes tokens.
    """
    
    # Scopes needed for Gmail read, Calendar write, and Tasks write access
    SCOPES = [
        "https://www.googleapis.com/auth/gmail.readonly",
        "https://www.googleapis.com/auth/calendar",
        "https://www.googleapis.com/auth/tasks"
    ]

    @classmethod
    def _get_flow(cls) -> Flow:
        """
        Builds the standard Google Flow client using settings credentials.
        """
        client_config = {
            "web": {
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "project_id": settings.GOOGLE_PROJECT_ID
            }
        }
        return Flow.from_client_config(
            client_config=client_config,
            scopes=cls.SCOPES,
            redirect_uri=settings.GOOGLE_REDIRECT_URI
        )

    @classmethod
    def get_authorization_url(cls) -> tuple[str, str]:
        """
        Generates the Google OAuth login consent page URL and returns it
        along with the generated PKCE code verifier.
        """
        flow = cls._get_flow()
        authorization_url, _ = flow.authorization_url(
            access_type="offline",
            prompt="consent"
        )
        return authorization_url, flow.code_verifier

    @classmethod
    def exchange_code_for_tokens(
        cls, 
        db: Session, 
        user_id: int, 
        code: str, 
        code_verifier: str | None = None
    ) -> GoogleCredential:
        """
        Exchanges the authorization code for tokens, verifying it with the PKCE code_verifier.
        Saves tokens in the database.
        """
        flow = cls._get_flow()
        flow.fetch_token(code=code, code_verifier=code_verifier)
        credentials = flow.credentials


        return CredentialRepository.create_or_update(
            db=db,
            user_id=user_id,
            access_token=credentials.token,
            refresh_token=credentials.refresh_token,
            token_uri=credentials.token_uri,
            client_id=credentials.client_id,
            client_secret=credentials.client_secret,
            scopes=",".join(credentials.scopes) if credentials.scopes else None,
            expiry=credentials.expiry
        )

    @classmethod
    def load_user_credentials(cls, db: Session, user_id: int) -> Credentials | None:
        """
        Loads stored credentials, checks if access token has expired,
        refreshes it automatically if needed, and saves updated tokens.
        """
        db_cred = CredentialRepository.get_by_user_id(db, user_id)
        if not db_cred:
            return None

        # Build Google API Credentials object from database values
        google_creds = Credentials(
            token=db_cred.access_token,
            refresh_token=db_cred.refresh_token,
            token_uri=db_cred.token_uri,
            client_id=db_cred.client_id,
            client_secret=db_cred.client_secret,
            scopes=db_cred.scopes.split(",") if db_cred.scopes else cls.SCOPES,
            expiry=db_cred.expiry
        )

        # Refresh if token expired
        if google_creds.expired:
            try:
                google_creds.refresh(Request())
                # Update refreshed values in database
                CredentialRepository.create_or_update(
                    db=db,
                    user_id=user_id,
                    access_token=google_creds.token,
                    refresh_token=google_creds.refresh_token,
                    token_uri=google_creds.token_uri,
                    client_id=google_creds.client_id,
                    client_secret=google_creds.client_secret,
                    scopes=",".join(google_creds.scopes) if google_creds.scopes else db_cred.scopes,
                    expiry=google_creds.expiry
                )
            except Exception:
                # Refresh failed (e.g. permission revoked)
                return None

        return google_creds
