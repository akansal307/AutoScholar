class EventBus:
    """
    A simple announcement board.
    Someone says "this happened" (publish), and everyone who said
    "tell me when this happens" (subscribe) gets notified.
    """

    def __init__(self):
        # event name -> list of functions waiting for that event
        # e.g. {"agent_finished": [print_it, log_it]}
        self._listeners = {}
        self._history = []    # log of every event that was published

    def subscribe(self, event_name, callback):
        # register a function to be called when event_name happens
        if event_name not in self._listeners:
            self._listeners[event_name] = []
        self._listeners[event_name].append(callback)

    def unsubscribe(self, event_name, callback):
        # stop listening
        if event_name in self._listeners and callback in self._listeners[event_name]:
            self._listeners[event_name].remove(callback)

    def publish(self, event_name, data=None):
        # announce an event; every listener gets called with the data
        self._history.append((event_name, data))
        for callback in self._listeners.get(event_name, []):
            callback(data)

    def get_history(self):
        return list(self._history)

    def __str__(self):
        return f"EventBus({len(self._listeners)} event types)"

"""
BaseAgent	what every worker looks like
AgentMemory	the shared table where workers leave results
EventBus	the announcement board (“Reader finished”)
Orchestrator	the manager who runs workers in order """