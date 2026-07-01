from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Dict, Any, List

from app.database.session import get_db
from app.schemas.chat import ChatRequest, ChatResponse
from app.agents.conversational import ConversationalAgent
from app.models.email import Email

router = APIRouter()
agent = ConversationalAgent()


@router.post("/chat", response_model=ChatResponse, summary="Send a natural-language query to the AI Assistant")
def chat_assistant(request: ChatRequest, db: Session = Depends(get_db)) -> ChatResponse:
    """
    RAG chat endpoint. Receives user prompt, queries matching database emails,
    and returns LLaMA conversational summaries.
    """
    try:
        # 1. Classify intent
        intent = agent.classify_intent(request.message)
        
        # 2. Retrieve matched emails
        emails = agent.execute_retrieval(db, intent)
        
        # 3. Generate response
        conversational_text = agent.generate_response(
            message=request.message, 
            emails=emails, 
            assistant_name=request.assistant_name
        )
        
        return ChatResponse(response=conversational_text)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate assistant response: {str(e)}"
        )


@router.get("/inbox", summary="Get all synced emails with AI classifications")
def get_inbox_emails(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    """
    Returns a list of all synced emails, ordered by received date,
    including priority, summary, category, and scheduling states.
    """
    try:
        emails = db.query(Email).order_by(Email.received_at.desc()).all()
        result = []
        for email in emails:
            result.append({
                "id": email.id,
                "gmail_id": email.gmail_id,
                "sender": email.sender,
                "recipient": email.recipient,
                "subject": email.subject,
                "snippet": email.snippet,
                "body": email.body,
                "received_at": email.received_at.isoformat(),
                "is_read": email.is_read,
                "category": email.category,
                "summary": email.summary,
                "priority": email.priority,
                "processed": email.processed
            })
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve inbox database: {str(e)}"
        )


@router.get("/notifications", summary="Get unread counts for automated events and tasks")
def get_unread_notifications() -> Dict[str, int]:
    """
    Returns counts of unread Google Calendar events and Google Tasks scheduled by co-pilot.
    """
    try:
        from app.services.notifications import NotificationService
        return NotificationService.get_unread_counts()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to read notifications: {str(e)}"
        )


@router.post("/notifications/read", summary="Reset unread notification counts for calendar or tasks")
def mark_notifications_as_read(type: str) -> Dict[str, str]:
    """
    Resets calendar or tasks unread notification counts to 0.
    """
    if type not in ["calendar", "tasks"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid type. Choose 'calendar' or 'tasks'."
        )

    try:
        from app.services.notifications import NotificationService
        if type == "calendar":
            NotificationService.reset_unread_calendar()
        else:
            NotificationService.reset_unread_tasks()
        return {"status": "success", "message": f"Reset {type} unread notifications."}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to reset notification: {str(e)}"
        )
