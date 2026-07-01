from sqlalchemy.orm import Session
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials

from app.core.logger import logger
from app.services.google_auth import GoogleAuthService
from app.schemas.email_analysis import MeetingEvent


class CalendarService:
    """
    Service wrapper for Google Calendar API operations.
    Schedules meetings and events in the user's primary calendar.
    """

    @classmethod
    def create_event(
        cls, 
        db: Session, 
        user_id: int, 
        event_data: MeetingEvent, 
        description: str | None = None
    ) -> str | None:
        """
        Creates a new event in the user's Google Calendar.
        Returns the created Google Calendar Event ID.
        """
        try:
            # 1. Resolve and refresh user credentials
            credentials = GoogleAuthService.load_user_credentials(db, user_id)
            if not credentials:
                logger.error(f"Cannot schedule calendar event: User ID {user_id} credentials not found.")
                return None

            # 2. Build the Google Calendar API client
            service = build("calendar", "v3", credentials=credentials)

            # 3. Format the event payload matching Google Calendar API schema
            # Strip Z or timezone offset if present, forcing Google Calendar to read it as local time in Asia/Kolkata
            start_dt = event_data.start_time
            if start_dt.endswith("Z"):
                start_dt = start_dt[:-1]
            elif "+" in start_dt:
                start_dt = start_dt.split("+")[0]

            end_dt = event_data.end_time
            if end_dt.endswith("Z"):
                end_dt = end_dt[:-1]
            elif "+" in end_dt:
                end_dt = end_dt.split("+")[0]

            event_body = {
                "summary": event_data.summary,
                "description": description or "Scheduled automatically by your AI Executive Assistant.",
                "start": {
                    "dateTime": start_dt,
                    "timeZone": "Asia/Kolkata",
                },
                "end": {
                    "dateTime": end_dt,
                    "timeZone": "Asia/Kolkata",
                },
                "reminders": {
                    "useDefault": True
                }
            }

            # 4. Insert event into user's primary calendar
            created_event = service.events().insert(
                calendarId="primary", 
                body=event_body
            ).execute()

            event_id = created_event.get("id")
            logger.info(f"Successfully scheduled Google Calendar event: {event_data.summary} (ID: {event_id})")
            
            # Increment unread calendar notifications
            try:
                from app.services.notifications import NotificationService
                NotificationService.increment_unread_calendar()
            except Exception as e:
                logger.error(f"Failed to increment calendar notification count: {str(e)}")

            return event_id

        except Exception as e:
            logger.error(f"Failed to create Google Calendar event for user {user_id}: {str(e)}")
            return None
