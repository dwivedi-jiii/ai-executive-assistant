from datetime import datetime
from sqlalchemy.orm import Session
from app.models.credential import GoogleCredential


class CredentialRepository:
    """
    Repository class handling operations on the GoogleCredential model.
    """
    @staticmethod
    def get_by_user_id(db: Session, user_id: int) -> GoogleCredential | None:
        """
        Retrieves credentials stored for a specific user ID.
        """
        return db.query(GoogleCredential).filter(GoogleCredential.user_id == user_id).first()

    @staticmethod
    def create_or_update(
        db: Session,
        user_id: int,
        access_token: str,
        refresh_token: str | None,
        token_uri: str,
        client_id: str,
        client_secret: str,
        scopes: str | None,
        expiry: datetime | None
    ) -> GoogleCredential:
        """
        Saves OAuth credentials. If they already exist for the user, updates the fields.
        Keeps existing refresh_token if none is supplied in updates.
        """
        cred = db.query(GoogleCredential).filter(GoogleCredential.user_id == user_id).first()
        
        if cred:
            cred.access_token = access_token
            # Refresh token is only sent by Google on first consent. We preserve it.
            if refresh_token:
                cred.refresh_token = refresh_token
            cred.token_uri = token_uri
            cred.client_id = client_id
            cred.client_secret = client_secret
            cred.scopes = scopes
            cred.expiry = expiry
        else:
            cred = GoogleCredential(
                user_id=user_id,
                access_token=access_token,
                refresh_token=refresh_token,
                token_uri=token_uri,
                client_id=client_id,
                client_secret=client_secret,
                scopes=scopes,
                expiry=expiry
            )
            db.add(cred)
            
        db.commit()
        db.refresh(cred)
        return cred
