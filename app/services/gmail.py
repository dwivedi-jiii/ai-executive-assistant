import base64
from datetime import datetime
from email.utils import parsedate_to_datetime
from typing import Dict, Any, List
from googleapiclient.discovery import build
from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.email import Email
from app.repositories.email import EmailRepository
from app.services.google_auth import GoogleAuthService


class GmailService:
    """
    Service class responsible for interacting with the Gmail API.
    Handles querying the inbox, parsing MIME types, and inserting new messages into PostgreSQL.
    """

    @classmethod
    def _parse_message_headers(cls, payload: Dict[str, Any]) -> Dict[str, str]:
        """
        Parses headers (Subject, From, To, Date) from the raw Gmail message payload.
        """
        headers = payload.get("headers", [])
        parsed_headers = {"Subject": "(No Subject)", "From": "", "To": "", "Date": ""}
        
        for header in headers:
            name = header.get("name")
            value = header.get("value")
            if name in parsed_headers:
                parsed_headers[name] = value
                
        return parsed_headers

    @classmethod
    def _extract_body(cls, payload: Dict[str, Any]) -> str:
        """
        Recursively extracts and decodes the plain text body from a Gmail message payload.
        Fallback to HTML if plain text part is missing.
        """
        mime_type = payload.get("mimeType")
        body_data = payload.get("body", {}).get("data")
        
        # Base Case: Single-part message body
        if body_data and mime_type == "text/plain":
            return base64.urlsafe_b64decode(body_data).decode("utf-8", errors="ignore")
            
        # Recursive Case: Multi-part message body
        parts = payload.get("parts", [])
        text_content = []
        html_content = []
        
        for part in parts:
            part_mime = part.get("mimeType")
            part_body = part.get("body", {}).get("data")
            
            if part_mime == "text/plain" and part_body:
                text_content.append(base64.urlsafe_b64decode(part_body).decode("utf-8", errors="ignore"))
            elif part_mime == "text/html" and part_body:
                html_content.append(base64.urlsafe_b64decode(part_body).decode("utf-8", errors="ignore"))
            elif "parts" in part:
                # Nested parts recursion
                text_content.append(cls._extract_body(part))
                
        # Prefer plain text, fallback to HTML
        if text_content:
            return "\n".join(text_content)
        elif html_content:
            return "\n".join(html_content)
            
        return ""

    @classmethod
    def sync_inbox(cls, db: Session, user_id: int, max_results: int = 20) -> List[Email]:
        """
        Connects to Gmail, fetches recent messages, and saves un-synced emails to the database.
        """
        # 1. Load authenticated credentials
        creds = GoogleAuthService.load_user_credentials(db, user_id)
        if not creds:
            logger.warning(f"Unable to sync inbox: No Google credentials found for user {user_id}")
            return []

        # 2. Build Gmail client
        service = build("gmail", "v1", credentials=creds)
        
        try:
            # 3. Retrieve recent email ID list from Gmail
            results = service.users().messages().list(userId="me", maxResults=max_results).execute()
            messages = results.get("messages", [])
            
            synced_emails = []
            
            for msg_summary in messages:
                gmail_id = msg_summary.get("id")
                thread_id = msg_summary.get("threadId")
                
                # Check database repository if email has already been synced
                if EmailRepository.get_by_gmail_id(db, gmail_id):
                    continue  # Skip duplicate syncs
                
                # Fetch full raw email details
                raw_msg = service.users().messages().get(userId="me", id=gmail_id, format="full").execute()
                payload = raw_msg.get("payload", {})
                snippet = raw_msg.get("snippet", "")
                
                # Parse metadata and body
                headers = cls._parse_message_headers(payload)
                body = cls._extract_body(payload)
                
                # Parse Date header to standard datetime timezone object
                try:
                    received_at = parsedate_to_datetime(headers["Date"])
                    # Remove timezone details for simple PostgreSQL timestamp storage
                    received_at = received_at.replace(tzinfo=None)
                except Exception:
                    received_at = datetime.utcnow()
                    
                # Create Email database object
                email_obj = Email(
                    user_id=user_id,
                    gmail_id=gmail_id,
                    thread_id=thread_id,
                    sender=headers["From"],
                    recipient=headers["To"],
                    subject=headers["Subject"],
                    snippet=snippet,
                    body=body,
                    received_at=received_at,
                    is_read=False
                )
                
                # Persist to database repository
                saved_email = EmailRepository.create(db, email_obj)
                
                # Analyze the email using our AI agent immediately
                try:
                    from app.agents.analyzer import EmailAnalyzerAgent
                    analyzer = EmailAnalyzerAgent()
                    logger.info(f"Running AI analysis on email: {headers['Subject']}")
                    analysis = analyzer.analyze_email(
                        sender=saved_email.sender,
                        subject=saved_email.subject,
                        body=saved_email.body or saved_email.snippet or ""
                    )
                    saved_email.category = analysis.category
                    saved_email.summary = analysis.summary
                    saved_email.processed = True
                    
                    # Calculate final priority score using our PriorityEngine
                    from app.services.priority import PriorityEngine
                    priority_val, priority_reason = PriorityEngine.calculate_priority(
                        subject=saved_email.subject,
                        sender=saved_email.sender,
                        analysis=analysis
                    )
                    saved_email.priority = priority_val
                    
                    # Save the analysis details to PostgreSQL
                    db.commit()
                    logger.info(
                        f"AI analysis completed: {headers['Subject']} -> "
                        f"Category: {analysis.category}, Priority: {priority_val} ({priority_reason})"
                    )

                    # Trigger Calendar and Tasks automations immediately
                    try:
                        from app.services.automation import AutomationService
                        AutomationService.process_email_actions(
                            db=db,
                            user_id=user_id,
                            email=saved_email,
                            analysis=analysis
                        )
                    except Exception as auto_err:
                        logger.error(f"Automation execution failed for email {gmail_id}: {str(auto_err)}")
                except Exception as ai_err:
                    logger.error(f"Failed to analyze email {gmail_id} with LLM: {str(ai_err)}")
                
                synced_emails.append(saved_email)
                logger.info(f"Successfully synced and processed email: {headers['Subject']} (ID: {gmail_id})")
                
            return synced_emails

            
        except Exception as e:
            logger.error(f"Gmail sync failed for user {user_id}: {str(e)}")
            return []
