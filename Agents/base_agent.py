from abc import ABC, abstractmethod

from Core.exceptions import AgentError, AutoScholarError


class BaseAgent(ABC):
    """
    Parent class of every agent (Search, Reader, Analyst, Critic, Writer...).
    It handles the common things: name, shared memory, and error handling.
    Each child agent only has to write its own `execute()`.
    """

    def __init__(self, name, memory):
        self.name = name        # e.g. "CriticAgent"
        self.memory = memory    # the shared AgentMemory object

    @abstractmethod
    def execute(self):
        # every child agent MUST write this: its actual job
        pass

    def run(self):
        # this is what the Orchestrator calls, not execute() directly
        print(f"[{self.name}] started")
        try:
            result = self.execute()
        except AutoScholarError:
            raise                                   # our own errors pass through as they are
        except Exception as e:
            raise AgentError(self.name, str(e))     # wrap any other error
        print(f"[{self.name}] finished")
        return result

    # small helpers so child agents don't repeat themselves
    def read(self, key):
        return self.memory.get(key)

    def write(self, key, value):
        self.memory.set(key, value, agent_name=self.name)

    def __str__(self):
        return f"Agent({self.name})"