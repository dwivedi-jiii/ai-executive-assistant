from pydantic import BaseModel, Field


class DeadlineTask(BaseModel):
    """
    Structured extraction of a task or deadline mentioned in an email.
    """
    title: str = Field(
        ...,
        description="Descriptive short title for the task (e.g., 'Submit Assignment 3', 'Review slide deck')."
    )
    due_date: str = Field(
        ...,
        description="ISO 8601 formatted date/time string when the task is due (e.g., 'YYYY-MM-DD' or 'YYYY-MM-DDTHH:MM:SSZ')."
    )


class MeetingEvent(BaseModel):
    """
    Structured extraction of a meeting or calendar event request.
    """
    summary: str = Field(
        ...,
        description="Descriptive title for the meeting (e.g., 'CCDS Micro-specialization meeting', 'Sync with Professor Soumyajit')."
    )
    start_time: str = Field(
        ...,
        description="ISO 8601 formatted start date/time (e.g., 'YYYY-MM-DDTHH:MM:SS')."
    )
    end_time: str = Field(
        ...,
        description="ISO 8601 formatted end date/time (e.g., 'YYYY-MM-DDTHH:MM:SS'). End time should default to 1 hour after start time if not specified."
    )


class EmailAnalysisResult(BaseModel):
    """
    Pydantic schema representing the structured extraction results
    returned by the LLM Email Analyzer Agent, including nested deadlines and meetings.
    """
    category: str = Field(
        ...,
        description="The classification category of the email. Choose ONLY from: 'Work', 'Personal', 'Promotions', 'Newsletters', 'Social', 'Spam'."
    )
    summary: str = Field(
        ...,
        description="A concise 1-to-2 sentence summary of the core message or request inside the email."
    )
    action_items: list[str] = Field(
        default=[],
        description="A list of specific tasks the recipient is asked to perform. Leave empty if no actionable tasks exist."
    )
    deadlines: list[DeadlineTask] = Field(
        default=[],
        description="A list of structured deadlines and due dates found in the email. Leave empty if no deadlines exist."
    )
    meetings: list[MeetingEvent] = Field(
        default=[],
        description="A list of structured meeting requests, video calls, or interviews with times. Leave empty if no meetings exist."
    )
    suggested_priority: int = Field(
        ...,
        description="Suggested priority rating. Use: 3 (High) for urgent tasks, deadlines, academic portal alerts, or OTPs; 2 (Medium) for regular work/personal communications; 1 (Low) for newsletter lists, spam, social updates, or promotional advertisements."
    )
    priority_reason: str = Field(
        ...,
        description="A brief 1-sentence rationale explaining why the email was assigned this priority level."
    )
