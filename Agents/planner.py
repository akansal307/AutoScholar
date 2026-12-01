import json

from Agents.base_agent import BaseAgent
from Core.exceptions import AgentError
from Core.factory import create_llm
from LLMs.base_llm import BaseLLM


class PlannerAgent(BaseAgent):
    """Turns the research topic into focused search questions."""

    MAX_QUESTIONS = 5

    def __init__(self, memory, llm: BaseLLM | None = None):
        super().__init__("PlannerAgent", memory)
        self._llm = llm if llm is not None else create_llm()

    def execute(self):
        topic = self.read("topic")
        if not isinstance(topic, str) or not topic.strip():
            raise AgentError(self.name, "research topic must be a non-empty string")

        prompt = (
            "Create 3 to 5 concise, distinct academic search queries for this "
            "research topic. Cover different relevant aspects and make each "
            "query understandable on its own. Return valid JSON only, using "
            'this shape: {"sub_questions": ["query 1", "query 2"]}.\n\n'
            f"Research topic: {topic.strip()}"
        )
        response = self._llm.generate(prompt)
        try:
            plan = json.loads(response)
        except (TypeError, json.JSONDecodeError) as error:
            raise AgentError(self.name, "LLM returned invalid JSON for the search plan") from error

        if isinstance(plan, dict):
            plan = plan.get("sub_questions")
        if not isinstance(plan, list):
            raise AgentError(self.name, "search plan must contain a list of sub_questions")

        questions = []
        seen = set()
        for item in plan:
            if not isinstance(item, str):
                raise AgentError(self.name, "every search question must be a string")
            question = item.strip()
            normalized = question.casefold()
            if question and normalized not in seen:
                questions.append(question)
                seen.add(normalized)

        if not questions:
            raise AgentError(self.name, "LLM returned no usable search questions")
        if len(questions) > self.MAX_QUESTIONS:
            raise AgentError(
                self.name,
                f"search plan must contain at most {self.MAX_QUESTIONS} questions",
            )

        self.write("sub_questions", questions)
        return questions