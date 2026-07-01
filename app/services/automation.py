from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.email import Email
from app.schemas.email_analysis import EmailAnalysisResult, DeadlineTask
from app.services.calendar import CalendarService
from app.services.tasks import TasksService


class AutomationService:
    """
    Orchestrator responsible for executing calendar and task automations
    based on the structured outputs returned by the AI Email Analyzer.
    """

    @classmethod
    def process_email_actions(
        cls, 
        db: Session, 
        user_id: int, 
        email: Email, 
        analysis: EmailAnalysisResult
    ) -> None:
        """
        Processes extracted meeting requests, deadlines, and general action items,
        creating calendar events and Google tasks.
        """
        logger.info(f"Orchestrating automations for email: '{email.subject}' (ID: {email.id})")

        # Context description to attach to Google events/tasks
        notes_context = (
            f"Reference Email Subject: {email.subject}\n"
            f"Sender: {email.sender}\n\n"
            f"AI Summary:\n{analysis.summary}"
        )

        # 1. Schedule Calendar Events
        if analysis.meetings:
            logger.info(f"Found {len(analysis.meetings)} meeting requests to schedule.")
            for meeting in analysis.meetings:
                CalendarService.create_event(
                    db=db,
                    user_id=user_id,
                    event_data=meeting,
                    description=notes_context
                )

        # 2. Create Tasks for Deadlines
        # Track deadline titles to avoid duplicate creations if they are also listed as action items
        created_titles = set()
        if analysis.deadlines:
            logger.info(f"Found {len(analysis.deadlines)} deadlines to schedule as tasks.")
            for deadline in analysis.deadlines:
                created_titles.add(deadline.title.lower())
                TasksService.create_task(
                    db=db,
                    user_id=user_id,
                    task_data=deadline,
                    notes=notes_context
                )

        # 3. Create Tasks for general Action Items (without dates)
        if analysis.action_items:
            # Filter out general action items that were already created as deadlines
            general_actions = [
                action for action in analysis.action_items 
                if action.lower() not in created_titles
            ]
            if general_actions:
                logger.info(f"Found {len(general_actions)} general action items to schedule as tasks.")
                for action in general_actions:
                    # Convert plain string action item to a DeadlineTask object without a due date
                    task_obj = DeadlineTask(
                        title=action,
                        due_date=""  # Empty due date creates task without a deadline
                    )
                    TasksService.create_task(
                        db=db,
                        user_id=user_id,
                        task_data=task_obj,
                        notes=notes_context
                    )
