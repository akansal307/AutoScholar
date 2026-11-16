class AutoScholarError(Exception):
    """
    Parent of every error in this project.
    If someone writes `except AutoScholarError`, they catch
    all of our own errors but nothing else.
    """
    pass


class AgentError(AutoScholarError):
    """An agent failed while doing its job."""

    def __init__(self, agent_name, message):
        self.agent_name = agent_name
        super().__init__(f"[{agent_name}] {message}")


class MemoryKeyError(AutoScholarError):
    """An agent asked AgentMemory for a key that was never stored."""

    def __init__(self, key):
        self.key = key
        super().__init__(f"Key '{key}' not found in memory")


class LLMError(AutoScholarError):
    """The LLM API call failed (bad key, no internet, rate limit...)."""
    pass


class TokenLimitError(AutoScholarError):
    """We used more tokens than the budget allows."""

    def __init__(self, used, limit):
        self.used = used
        self.limit = limit
        super().__init__(f"Token limit exceeded: used {used}, limit {limit}")


class ConfigError(AutoScholarError):
    """Something is wrong or missing in config.yaml."""
    pass