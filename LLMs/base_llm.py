from abc import ABC, abstractmethod


class BaseLLM(ABC):
    """Common text-generation interface for language-model providers."""

    @abstractmethod
    def generate(self, prompt: str) -> str:
        """Return generated text for a prompt."""
        ...