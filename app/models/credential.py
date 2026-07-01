from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database.session import Base


class GoogleCredential(Base):
    """
    SQLAlchemy model storing encrypted or raw Google OAuth2 tokens.
    Linked 1-to-1 with a User.
    """
    __tablename__ = "google_credentials"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    
    access_token = Column(String, nullable=True)
    refresh_token = Column(String, nullable=True)
    token_uri = Column(String, nullable=False)
    client_id = Column(String, nullable=False)
    client_secret = Column(String, nullable=False)
    scopes = Column(String, nullable=True)
    expiry = Column(DateTime, nullable=True)

    # Relationships
    user = relationship("User", back_populates="credential")
