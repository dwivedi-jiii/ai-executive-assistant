from typing import List
from sqlalchemy.orm import Session
from app.models.email import Email


class EmailRepository:
    """
    Repository class handling operations on the Email model.
    """
    @staticmethod
    def get_by_gmail_id(db: Session, gmail_id: str) -> Email | None:
        """
        Retrieves a stored email by its Google message ID hash.
        Used to prevent duplicate insertions.
        """
        return db.query(Email).filter(Email.gmail_id == gmail_id).first()

    @staticmethod
    def create(db: Session, email_obj: Email) -> Email:
        """
        Inserts a new email record into PostgreSQL.
        """
        db.add(email_obj)
        db.commit()
        db.refresh(email_obj)
        return email_obj

    @staticmethod
    def get_unprocessed_emails(db: Session) -> List[Email]:
        """
        Retrieves all emails fetched from Gmail that haven't been run through the LLM.
        """
        return db.query(Email).filter(Email.processed == False).all()

    @staticmethod
    def list_emails(db: Session, skip: int = 0, limit: int = 50) -> List[Email]:
        """
        Lists stored emails sorted by receipt time.
        """
        return db.query(Email).order_by(Email.received_at.desc()).offset(skip).limit(limit).all()
