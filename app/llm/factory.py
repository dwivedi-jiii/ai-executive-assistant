from app.llm.base import LLMService
from app.llm.groq_llama import GroqLlamaService


def get_llm_service() -> LLMService:
    """
    Factory function returning the active LLM service implementation.
    Defaults to Groq LLaMA for free development.
    Can be expanded to load OpenAI or Gemini based on environment settings.
    """
    # Simply returns the Groq LLaMA implementation
    return GroqLlamaService()
