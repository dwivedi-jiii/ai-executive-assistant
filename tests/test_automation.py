from unittest.mock import MagicMock, patch
from app.models.email import Email
from app.schemas.email_analysis import EmailAnalysisResult, DeadlineTask, MeetingEvent
from app.services.automation import AutomationService


@patch("app.services.automation.CalendarService")
@patch("app.services.automation.TasksService")
def test_automation_service_orchestration(mock_tasks_service, mock_calendar_service) -> None:
    """
    Verifies that the AutomationService reads extracted meetings, deadlines, and general action
    items, and routes them to Google Calendar and Google Tasks services with correct formats.
    """
    mock_db = MagicMock()
    mock_email = Email(
        id=42,
        sender="professor@iitkgp.ac.in",
        subject="Project Submission and Feedback Sync",
        body="Please submit your draft by Monday and join the Google Meet sync."
    )

    mock_analysis = EmailAnalysisResult(
        category="Work",
        summary="Submit project draft before Monday meeting.",
        action_items=["Read professor feedback notes"],  # General action item
        deadlines=[
            DeadlineTask(title="Submit project draft", due_date="2026-07-06")  # Deadline task
        ],
        meetings=[
            MeetingEvent(
                summary="CCDS Feedback Sync",
                start_time="2026-07-06T18:00:00",
                end_time="2026-07-06T19:00:00"
            )
        ],
        suggested_priority=3,
        priority_reason="Academic submission deadline and meeting"
    )

    # Execute orchestrator
    AutomationService.process_email_actions(
        db=mock_db,
        user_id=1,
        email=mock_email,
        analysis=mock_analysis
    )

    # 1. Assert Calendar Event Creation
    mock_calendar_service.create_event.assert_called_once()
    cal_kwargs = mock_calendar_service.create_event.call_args[1]
    assert cal_kwargs["event_data"].summary == "CCDS Feedback Sync"
    assert cal_kwargs["event_data"].start_time == "2026-07-06T18:00:00"

    # 2. Assert Google Tasks Creation (should be 2 calls: 1 deadline + 1 general action)
    assert mock_tasks_service.create_task.call_count == 2

    # Verify first task call (the deadline task)
    task1_kwargs = mock_tasks_service.create_task.call_args_list[0][1]
    assert task1_kwargs["task_data"].title == "Submit project draft"
    assert task1_kwargs["task_data"].due_date == "2026-07-06"

    # Verify second task call (the general action item task without due date)
    task2_kwargs = mock_tasks_service.create_task.call_args_list[1][1]
    assert task2_kwargs["task_data"].title == "Read professor feedback notes"
    assert task2_kwargs["task_data"].due_date == ""
