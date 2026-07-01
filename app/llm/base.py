from abc import ABC, abstractmethod
from typing import Type, TypeVar
from pydantic import BaseModel

# Type variable constrained to Pydantic BaseModels
# This is a generic type showing that generate_structured_output returns the exact model type we request
T = TypeVar("T", bound=BaseModel)


class LLMService(ABC):
    """
    Abstract Base Class defining the interface for LLM services.
    Enables pluggable, swap-in/swap-out LLM client implementations.
    """

    @abstractmethod
    def generate_text(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.1
    ) -> str:
        """
        Generates standard unstructured text response.
        """
        pass

    @abstractmethod
    def generate_structured_output(
        self,
        prompt: str,
        response_model: Type[T],
        system_prompt: str | None = None,
        temperature: float = 0.1
    ) -> T:
        """
        Generates a structured JSON response and parses it into the provided Pydantic model.
        """
        pass
