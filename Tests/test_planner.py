import pytest

from Agents.planner import PlannerAgent
from Agents.search_and_reader_agents import SearchAgent
from Core.exceptions import AgentError
from Core.memory import AgentMemory
from LLMs.base_llm import BaseLLM
from Models.paper import Paper


class FakeLLM(BaseLLM):
    def __init__(self, response):
        self.response = response
        self.prompt = None

    def generate(self, prompt):
        self.prompt = prompt
        return self.response


def test_planner_writes_search_questions_from_topic():
    memory = AgentMemory()
    memory.set("topic", "Graph neural networks for drug discovery")
    llm = FakeLLM(
        '{"sub_questions": ["Graph neural networks for molecular property prediction", '
        '"Graph learning methods for drug discovery"]}'
    )

    questions = PlannerAgent(memory, llm=llm).run()

    assert questions == memory.get("sub_questions")
    assert len(questions) == 2
    assert "Graph neural networks for drug discovery" in llm.prompt


def test_planner_rejects_malformed_llm_response():
    memory = AgentMemory()
    memory.set("topic", "Graph neural networks")

    with pytest.raises(AgentError, match="invalid JSON"):
        PlannerAgent(memory, llm=FakeLLM("not JSON")).run()


def test_search_uses_planner_questions():
    class RecordingSource:
        def __init__(self):
            self.queries = []
            self.max_results = []
            self.paper = Paper(paper_id="paper-1", title="A paper")

        def search(self, query, max_results=10):
            self.queries.append(query)
            self.max_results.append(max_results)
            return [self.paper]

    memory = AgentMemory()
    expected = ["query one", "query two"]
    memory.set("topic", "unused topic fallback")
    memory.set("sub_questions", expected)
    source = RecordingSource()

    SearchAgent(memory, [source], max_results_per_query=2).run()

    assert source.queries == expected
    assert source.max_results == [2, 2]
