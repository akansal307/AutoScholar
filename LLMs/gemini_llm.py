import os
from typing import Protocol

from Core.exceptions import LLMError
from LLMs.base_llm import BaseLLM


class _Message(Protocol):
    content: object


class _ChatClient(Protocol):
    def invoke(self, prompt: str) -> _Message:
        ...


class GeminiLLM(BaseLLM):
    """Generate text with Gemini using GOOGLE_API_KEY from the environment."""

    def __init__(self, model: str, client: _ChatClient | None = None):
        self.model = model
        self._client = client

    def _get_client(self) -> _ChatClient:
        if self._client is None:
            api_key = os.getenv("GOOGLE_API_KEY")
            if not api_key:
                raise LLMError("Set the GOOGLE_API_KEY environment variable to use Gemini.")

            from langchain_google_genai import ChatGoogleGenerativeAI

            self._client = ChatGoogleGenerativeAI(
                model=self.model,
                google_api_key=api_key,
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
            raise LLMError(f"Gemini generation failed: {error}") from error

        if not isinstance(response.content, str):
            raise LLMError("Gemini returned a non-text response.")
        return response.content