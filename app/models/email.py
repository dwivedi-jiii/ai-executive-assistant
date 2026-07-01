from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database.session import Base


class Email(Base):
    """
    SQLAlchemy model representing a synced email message.
    Includes classification fields to be populated by the LLM agent.
    """
    __tablename__ = "emails"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    # Gmail API identifiers (gmail_id is unique to prevent duplicate syncs)
    gmail_id = Column(String, unique=True, index=True, nullable=False)
    thread_id = Column(String, index=True, nullable=False)
    
    # Email Metadata
    sender = Column(String, nullable=False)
    recipient = Column(String, nullable=False)
    subject = Column(String, nullable=False)
    snippet = Column(String, nullable=True)
    body = Column(Text, nullable=True)
    received_at = Column(DateTime, index=True, nullable=False)
    is_read = Column(Boolean, default=False)
    
    # Processing state (filled in by LLM / Priority engine in milestones 3 & 4)
    category = Column(String, nullable=True)  # Work, Personal, Spam, Promo, etc.
    summary = Column(Text, nullable=True)
    priority = Column(Integer, nullable=True)  # Numeric score computed by priority engine
    processed = Column(Boolean, default=False)  # True if LLM classification complete

    # Relationships
    user = relationship("User", back_populates="emails")
