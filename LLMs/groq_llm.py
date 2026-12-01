import os
from typing import Protocol

from Core.exceptions import LLMError
from LLMs.base_llm import BaseLLM


class _Message(Protocol):
    content: object


class _ChatClient(Protocol):
    def invoke(self, prompt: str) -> _Message:
        ...


class GroqLLM(BaseLLM):
    """Generate text with Groq using GROQ_API_KEY from the environment."""

    def __init__(self, model: str, client: _ChatClient | None = None):
        self.model = model
        self._client = client

    def _get_client(self) -> _ChatClient:
        if self._client is None:
            api_key = os.getenv("GROQ_API_KEY")
            if not api_key:
                raise LLMError("Set the GROQ_API_KEY environment variable to use Groq.")

            from langchain_groq import ChatGroq

            self._client = ChatGroq(
                model=self.model,
                api_key=api_key,
            )
        return self._client

    def generate(self, prompt: str) -> str:
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("prompt must be a non-empty string")

        try:
            response = self._get_client().invoke(prompt)
        except LLMError:
            raise
        except Exception as error:
            raise LLMError(f"Groq generation failed: {error}") from error

        if not isinstance(response.content, str):
            raise LLMError("Groq returned a non-text response.")
        return response.content
