from pathlib import Path
from unittest.mock import Mock

import pytest
import yaml

from Core.exceptions import ConfigError, LLMError
from Core.decorators import retry
from Core.factory import create_llm
from LLMs.gemini_llm import GeminiLLM
from LLMs.groq_llm import GroqLLM


class FakeMessage:
    def __init__(self, content):
        self.content = content


class FakeClient:
    def __init__(self, response=None, error=None):
        self.response = response or FakeMessage("Generated response")
        self.error = error
        self.prompt = None

    def invoke(self, prompt):
        self.prompt = prompt
        if self.error:
            raise self.error
        return self.response


def test_gemini_generate_returns_text_and_forwards_prompt():
    client = FakeClient()
    llm = GeminiLLM(model="test-gemini", client=client)

    assert llm.generate("Write one sentence.") == "Generated response"
    assert client.prompt == "Write one sentence."


def test_gemini_requires_environment_key_without_injected_client(monkeypatch):
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)

    with pytest.raises(LLMError, match="GOOGLE_API_KEY"):
        GeminiLLM(model="test-gemini").generate("Write one sentence.")


def test_gemini_wraps_client_errors():
    llm = GeminiLLM(
        model="test-gemini",
        client=FakeClient(error=RuntimeError("provider unavailable")),
    )

    with pytest.raises(LLMError, match="provider unavailable"):
        llm.generate("Write one sentence.")


def test_groq_generate_uses_mock_client():
    client = Mock()
    client.invoke.return_value = FakeMessage("Groq response")
    llm = GroqLLM(model="test-groq", client=client)

    assert llm.generate("Write one sentence.") == "Groq response"
    client.invoke.assert_called_once_with("Write one sentence.")


def test_groq_requires_environment_key_without_injected_client(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)

    with pytest.raises(LLMError, match="GROQ_API_KEY"):
        GroqLLM(model="test-groq").generate("Write one sentence.")


def test_factory_creates_gemini_from_config():
    llm = create_llm(config={"llm": {"provider": "gemini", "model": "test-model"}})

    assert isinstance(llm, GeminiLLM)
    assert llm.model == "test-model"


def test_factory_uses_provider_and_model_defaults_from_config():
    config_path = Path(__file__).resolve().parents[1] / "config.yaml"
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    llm = create_llm()

    assert isinstance(llm, GroqLLM)
    assert llm.model == config["llm"]["models"]["groq"]


def test_factory_creates_groq_by_name():
    llm = create_llm("groq")

    assert isinstance(llm, GroqLLM)


def test_factory_creates_groq_from_config():
    llm = create_llm(config={
        "llm": {
            "provider": "groq",
            "models": {"groq": "test-groq"},
        }
    })

    assert isinstance(llm, GroqLLM)
    assert llm.model == "test-groq"


def test_factory_rejects_unknown_provider():
    with pytest.raises(ConfigError, match="Unsupported LLM provider"):
        create_llm("unknown")


def test_retry_succeeds_after_transient_failures():
    calls = 0

    @retry(attempts=3)
    def flaky_call():
        nonlocal calls
        calls += 1
        if calls < 3:
            raise RuntimeError("temporary failure")
        return "success"

    assert flaky_call() == "success"
    assert calls == 3
