from collections.abc import Mapping
from pathlib import Path

import yaml

from Core.exceptions import ConfigError
from LLMs.base_llm import BaseLLM
from LLMs.gemini_llm import GeminiLLM
from LLMs.groq_llm import GroqLLM


def load_config() -> Mapping[str, object]:
    """Load the project configuration file."""
    path = Path(__file__).resolve().parent.parent / "config.yaml"
    try:
        with path.open(encoding="utf-8") as file:
            config = yaml.safe_load(file)
    except (OSError, yaml.YAMLError) as error:
        raise ConfigError(f"Could not load LLM configuration: {error}") from error

    if not isinstance(config, Mapping):
        raise ConfigError("config.yaml must contain a mapping.")
    return config


def create_llm(
    name: str | None = None,
    config: Mapping[str, object] | None = None,
) -> BaseLLM:
    """Create a provider using config.yaml by default; name/config can override it."""
    config = config if config is not None else load_config()
    llm_settings = config.get("llm", config)
    if not isinstance(llm_settings, Mapping):
        raise ConfigError("The 'llm' configuration must be a mapping.")

    provider = name if name is not None else llm_settings.get("provider")
    if not isinstance(provider, str):
        raise ConfigError("The LLM provider must be a string.")
    provider = provider.strip().lower()
    if provider not in {"gemini", "groq"}:
        raise ConfigError(f"Unsupported LLM provider: {provider!r}")

    model = llm_settings.get("model")
    if model is None:
        models = llm_settings.get("models", {})
        if not isinstance(models, Mapping):
            raise ConfigError("The 'llm.models' configuration must be a mapping.")
        model = models.get(provider)
    if not isinstance(model, str) or not model.strip():
        raise ConfigError("The LLM model must be a non-empty string.")

    if provider == "gemini":
        return GeminiLLM(model=model)
    return GroqLLM(model=model)