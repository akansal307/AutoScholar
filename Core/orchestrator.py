from Core.exceptions import AutoScholarError


class Orchestrator:
    """
    The manager of the agent line.
    It runs the agents one by one, in order, and announces
    what is happening on the EventBus.
    It does not do any research itself.
    """

    def __init__(self, memory, event_bus, stop_on_error=True):
        self.memory = memory              # shared AgentMemory
        self.event_bus = event_bus        # the announcement board
        self.stop_on_error = stop_on_error
        self.agents = []                  # agents to run, in order

    def add_agent(self, agent):
        # add one agent at the end of the line
        self.agents.append(agent)

    def run(self, topic):
        # start the whole pipeline for one research topic
        self.memory.set("topic", topic, agent_name="Orchestrator")
        self.event_bus.publish("pipeline_started", topic)

        failed = []    # names of agents that crashed

        for agent in self.agents:
            self.event_bus.publish("agent_started", agent.name)
            try:
                agent.run()    # BaseAgent.run() handles printing and wrapping errors
                self.event_bus.publish("agent_finished", agent.name)
            except AutoScholarError as e:
                failed.append(agent.name)
                self.event_bus.publish("agent_failed", (agent.name, str(e)))
                if self.stop_on_error:
                    break      # stop the line, later agents need this one's output

        self.event_bus.publish("pipeline_finished", failed)
        return failed

    def __str__(self):
        names = [agent.name for agent in self.agents]
        return f"Orchestrator({names})"

"""
What it is for: Each agent only knows its own job. Someone has to decide the order, 
start each one, and react when one fails. That is the Orchestrator. 
It is the only place that knows the whole pipeline."""
