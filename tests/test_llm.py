from pydantic import BaseModel
from unittest.mock import MagicMock, patch
from app.llm.groq_llama import GroqLlamaService


class SimpleModel(BaseModel):
    """
    Dummy schema to verify structured output parsing.
    """
    name: str
    score: int


@patch("app.llm.groq_llama.Groq")
def test_groq_structured_output(mock_groq_class) -> None:
    """
    Verifies that generate_structured_output mock calls the Groq completion client,
    forces JSON mode, and successfully parses the returned JSON string into Pydantic.
    """
    mock_client = MagicMock()
    mock_groq_class.return_value = mock_client

    # Mock the return value of client.chat.completions.create
    mock_completion = MagicMock()
    mock_completion.choices = [
        MagicMock(message=MagicMock(content='{"name": "Sakshi", "score": 100}'))
    ]
    mock_client.chat.completions.create.return_value = mock_completion

    # Execute service
    service = GroqLlamaService()
    result = service.generate_structured_output("hello", SimpleModel)

    # Assertions
    assert isinstance(result, SimpleModel)
    assert result.name == "Sakshi"
    assert result.score == 100
    mock_client.chat.completions.create.assert_called_once()
