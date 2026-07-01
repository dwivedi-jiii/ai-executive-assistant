import json
from typing import Type, TypeVar
from pydantic import BaseModel
from groq import Groq

from app.core.config import settings
from app.core.logger import logger
from app.llm.base import LLMService

T = TypeVar("T", bound=BaseModel)


class GroqLlamaService(LLMService):
    """
    Groq LLaMA implementation of the LLMService interface.
    """

    def __init__(self) -> None:
        # Initialize the official Groq client with settings API Key
        self.client = Groq(api_key=settings.GROQ_API_KEY)
        self.model = settings.GROQ_MODEL

    def generate_text(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.1
    ) -> str:
        """
        Generates standard unstructured text response using Groq completions.
        """
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        try:
            chat_completion = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature
            )
            return chat_completion.choices[0].message.content or ""
        except Exception as e:
            logger.error(f"Groq text generation failed: {str(e)}")
            raise RuntimeError(f"LLM generation failed: {str(e)}")

    def generate_structured_output(
        self,
        prompt: str,
        response_model: Type[T],
        system_prompt: str | None = None,
        temperature: float = 0.1
    ) -> T:
        """
        Generates a structured response via Groq JSON Mode, validating output with Pydantic.
        """
        # Inject instructions requiring the output to match the target JSON Schema
        schema_json = json.dumps(response_model.model_json_schema(), indent=2)
        system_instructions = (
            f"You are a strict data extraction agent. You MUST respond with a single JSON object "
            f"that conforms exactly to the following JSON Schema:\n{schema_json}\n"
            f"Do not include any preambles, explanations, or backticks (```json ... ```) in your output."
        )

        # Merge user system prompt if provided
        full_system_prompt = f"{system_prompt}\n\n{system_instructions}" if system_prompt else system_instructions

        messages = [
            {"role": "system", "content": full_system_prompt},
            {"role": "user", "content": prompt}
        ]

        try:
            # Call Groq API with JSON mode format forced
            chat_completion = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                response_format={"type": "json_object"}
            )
            response_content = chat_completion.choices[0].message.content or "{}"
            
            # Validate and parse the response content using Pydantic
            return response_model.model_validate_json(response_content)
        except Exception as e:
            logger.error(f"Groq structured output generation failed: {str(e)}")
            raise RuntimeError(f"LLM structured generation failed: {str(e)}")
