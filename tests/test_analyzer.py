from unittest.mock import MagicMock, patch
from app.agents.analyzer import EmailAnalyzerAgent
from app.schemas.email_analysis import EmailAnalysisResult


@patch("app.agents.analyzer.get_llm_service")
def test_analyzer_agent_success(mock_get_llm) -> None:
    """
    Verifies that the EmailAnalyzerAgent successfully queries the LLM service
    and returns the structured classification object.
    """
    mock_service = MagicMock()
    mock_get_llm.return_value = mock_service

    from app.schemas.email_analysis import MeetingEvent
    # Define mock response from LLM Service
    mock_result = EmailAnalysisResult(
        category="Work",
        summary="Query regarding internship interview scheduling.",
        action_items=["Reply to email to confirm availability."],
        deadlines=[],
        meetings=[
            MeetingEvent(
                summary="Internship Interview Sync",
                start_time="2026-07-10T15:00:00",
                end_time="2026-07-10T16:00:00"
            )
        ],
        suggested_priority=3,
        priority_reason="Contains active request to confirm internship interview schedules."
    )
    mock_service.generate_structured_output.return_value = mock_result

    # Execute agent
    agent = EmailAnalyzerAgent()
    analysis = agent.analyze_email(
        sender="recruiter@google.com",
        subject="Internship Interview",
        body="Hi Sakshi, we would love to schedule a video call next week."
    )

    # Assertions
    assert analysis.category == "Work"
    assert analysis.meetings[0].summary == "Internship Interview Sync"
    assert len(analysis.action_items) == 1
    mock_service.generate_structured_output.assert_called_once()
