from Core.exceptions import MemoryKeyError

class AgentMemory:
    """
    One shared storage that all agents use.
    An agent saves its result here with a key, e.g. "papers",
    and the next agent reads it using the same key.
    """

    def __init__(self):
        self._data = {}       # the actual storage: key -> value
        self._history = []    # log of who saved what, useful for debugging

    def set(self, key, value, agent_name="unknown"):
        # save a value (overwrites if the key already exists)
        self._data[key] = value
        self._history.append((agent_name, key))

    def get(self, key):
        # read a value; raise our own error if the key was never saved
        if key not in self._data:
            raise MemoryKeyError(key)
        return self._data[key]

    def get_or_default(self, key, default=None):
        # read a value, but return a default instead of raising an error
        return self._data.get(key, default)

    def has(self, key):
        return key in self._data

    def keys(self):
        return list(self._data.keys())

    def clear(self):
        # wipe everything, e.g. when starting a new research topic
        self._data = {}
        self._history = []

    def __str__(self):
        return f"AgentMemory({len(self._data)} keys: {self.keys()})"

"""
The agents run one after another (Planner → Search → Reader → Analyst → Critic → Writer). 
Instead of passing data directly between agents, each one saves its output in AgentMemory and reads what it needs"""
