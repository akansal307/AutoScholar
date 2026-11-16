from Core.exceptions import TokenLimitError


class TokenTracker:
    """
    Counts how many tokens we have used in total.
    Every LLM call costs tokens, and an API key has limits,
    so this keeps an eye on the budget.
    """

    def __init__(self, limit=100000, event_bus=None):
        self.limit = limit              # maximum tokens we allow ourselves
        self.event_bus = event_bus      # optional, to announce warnings
        self.used = 0                   # total tokens used so far
        self.usage_by_agent = {}        # agent name -> tokens used by that agent

    def add(self, agent_name, tokens):
        # call this after every LLM call
        self.used += tokens
        if agent_name not in self.usage_by_agent:
            self.usage_by_agent[agent_name] = 0
        self.usage_by_agent[agent_name] += tokens

        # warn once we pass 80% of the budget
        if self.event_bus is not None and self.used >= 0.8 * self.limit:
            self.event_bus.publish("token_warning", (self.used, self.limit))

        # stop everything if we went over the limit
        if self.used > self.limit:
            raise TokenLimitError(self.used, self.limit)

    def remaining(self):
        return self.limit - self.used

    def report(self):
        # a small summary, useful for the final output
        lines = [f"Total used: {self.used} / {self.limit}"]
        for name, tokens in self.usage_by_agent.items():
            lines.append(f"  {name}: {tokens}")
        return "\n".join(lines)

    def __str__(self):
        return f"TokenTracker({self.used}/{self.limit})"