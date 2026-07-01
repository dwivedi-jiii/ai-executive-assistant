from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient

from app.models.email import Email
from app.schemas.chat import IntentResult
from app.agents.conversational import ConversationalAgent


@patch("app.agents.conversational.get_llm_service")
def test_conversational_agent_flow(mock_get_llm) -> None:
    """
    Verifies the RAG ConversationalAgent pipeline:
    1. Intent classification matching database tools.
    2. Mock database query filtering for high-priority items.
    3. Conversational response generation integrating matching rows.
    """
    # 1. Mock the LLM service responses
    mock_service = MagicMock()
    mock_get_llm.return_value = mock_service

    # LLaMA intent response mock
    mock_intent = IntentResult(
        tool="get_high_priority",
        search_query="",
        limit=5,
        sort_order="desc"
    )
    mock_service.generate_structured_output.return_value = mock_intent
    mock_service.generate_text.return_value = "Here are your high priority emails:\n- OTP is 123456 from auth@bank.com"

    agent = ConversationalAgent()

    # 2. Assert Intent Classification
    intent = agent.classify_intent("What are my high priority emails?")
    assert intent.tool == "get_high_priority"

    # 3. Mock database query results
    mock_db = MagicMock()
    mock_email = Email(
        id=1,
        sender="auth@bank.com",
        subject="Your OTP is 123456",
        body="Security code: 123456",
        received_at=MagicMock(),
        priority=3,
        category="Work"
    )
    mock_db.query().filter().order_by().limit().all.return_value = [mock_email]

    # 4. Assert DB Retrieval matching
    emails = agent.execute_retrieval(mock_db, intent)
    assert len(emails) == 1
    assert emails[0].subject == "Your OTP is 123456"

    # 5. Assert Response Generation Context Synthesis
    response = agent.generate_response("What are my high priority emails?", emails)
    assert "OTP is 123456" in response


def test_chat_endpoint_integration(client: TestClient) -> None:
    """
    Verifies that the /assistant/chat endpoint accepts queries and returns responses.
    """
    # Patch the conversational agent calls inside the endpoint to bypass direct LLM queries
    with patch("app.api.v1.endpoints.assistant.agent") as mock_agent:
        mock_agent.classify_intent.return_value = IntentResult(tool="general_qa")
        mock_agent.execute_retrieval.return_value = []
        mock_agent.generate_response.return_value = "Hello Sakshi! I am your AI assistant."

        response = client.post(
            "/api/v1/assistant/chat",
            json={"message": "hello"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "response" in data
        assert data["response"] == "Hello Sakshi! I am your AI assistant."
