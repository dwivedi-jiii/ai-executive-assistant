from sqlalchemy.orm import Session
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials

from app.core.logger import logger
from app.services.google_auth import GoogleAuthService
from app.schemas.email_analysis import DeadlineTask


class TasksService:
    """
    Service wrapper for Google Tasks API operations.
    Creates tasks and to-dos in the user's default task list.
    """

    @classmethod
    def create_task(
        cls, 
        db: Session, 
        user_id: int, 
        task_data: DeadlineTask, 
        notes: str | None = None
    ) -> str | None:
        """
        Creates a new task in the user's default Google Tasks list.
        Returns the created Google Task ID.
        """
        try:
            # 1. Resolve and refresh user credentials
            credentials = GoogleAuthService.load_user_credentials(db, user_id)
            if not credentials:
                logger.error(f"Cannot create task: User ID {user_id} credentials not found.")
                return None

            # 2. Build the Google Tasks API client
            service = build("tasks", "v1", credentials=credentials)

            # 3. Format the task payload matching Google Tasks API schema
            # Google Tasks requires ISO 8601 extended format for 'due' (e.g. YYYY-MM-DDTHH:MM:SSZ)
            # Ensure the due date ends with Z or has an offset if LLaMA output only YYYY-MM-DD
            due_date_formatted = task_data.due_date
            if due_date_formatted:
                if due_date_formatted.endswith("Z"):
                    due_date_formatted = due_date_formatted[:-1]
                
                if len(due_date_formatted) == 10:  # e.g., '2026-07-10'
                    due_date_formatted = f"{due_date_formatted}T12:00:00+05:30"
                elif "+" not in due_date_formatted and "-" not in due_date_formatted:
                    due_date_formatted = f"{due_date_formatted}+05:30"
            else:
                due_date_formatted = None

            task_body = {
                "title": task_data.title,
                "notes": notes or "Created automatically by your AI Executive Assistant.",
            }
            if due_date_formatted:
                task_body["due"] = due_date_formatted

            # 4. Insert task into default user tasklist
            created_task = service.tasks().insert(
                tasklist="@default", 
                body=task_body
            ).execute()

            task_id = created_task.get("id")
            logger.info(f"Successfully created Google Task: {task_data.title} (ID: {task_id})")
            
            # Increment unread tasks notifications
            try:
                from app.services.notifications import NotificationService
                NotificationService.increment_unread_tasks()
            except Exception as e:
                logger.error(f"Failed to increment tasks notification count: {str(e)}")

            return task_id

        except Exception as e:
            logger.error(f"Failed to create Google Task for user {user_id}: {str(e)}")
            return None
