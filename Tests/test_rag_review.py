import main

from Agents.critic import CriticAgent
from Agents.writer import WriterAgent
from Core.memory import AgentMemory
from LLMs.base_llm import BaseLLM
from Models.chunk import Chunk
from Models.paper import Paper


class FakeLLM(BaseLLM):
    def __init__(self, responses):
        self.responses = list(responses)
        self.prompts = []

    def generate(self, prompt):
        self.prompts.append(prompt)
        return self.responses.pop(0)


class FakeVectorStore:
    def __init__(self, chunks):
        self.chunks = chunks
        self.queries = []

    def __len__(self):
        return len(self.chunks)

    def search(self, query, k=3):
        self.queries.append((query, k))
        return self.chunks[:k]


def test_writer_and_critic_use_retrieved_chunks():
    topic = "graph neural network methods"
    claim = "Message passing represents graph structure."
    chunk = Chunk(
        paper_id="paper-1",
        index=4,
        text="Message passing represents graph structure in a neural network.",
        page=2,
    )
    store = FakeVectorStore([chunk])
    memory = AgentMemory()
    memory.set("topic", topic)
    memory.set(
        "papers",
        [Paper(paper_id="paper-1", title="Graph Methods", authors=["A. Author"])],
    )
    memory.set("vector_store", store)
    writer_llm = FakeLLM([
        '{"review":"Message passing represents graph structure [S1].",'
        '"claims":[{"text":"Message passing represents graph structure.",'
        '"sources":["S1"]}]}'
    ])
    critic_llm = FakeLLM([
        '{"status":"supported","reason":"The chunk directly supports the claim.",'
        '"evidence_refs":["E1"]}'
    ])

    WriterAgent(memory, llm=writer_llm, top_k=2).run()
    critique = CriticAgent(memory, llm=critic_llm, top_k=3).run()

    assert store.queries == [(topic, 1), (claim, 1)]
    assert "[S1] Graph Methods, chunk 4, page 2" in writer_llm.prompts[0]
    assert "Message passing represents graph structure" in critic_llm.prompts[0]
    assert memory.get("review").endswith("[S1].")
    assert critique[0]["status"] == "supported"
    assert critique[0]["evidence"][0]["paper_id"] == "paper-1"


def test_pipeline_orders_writer_before_critic(monkeypatch):
    class NamedAgent:
        def __init__(self, name):
            self.name = name

    def fake_create_llm(config):
        assert config["llm"]["provider"] == "groq"
        return FakeLLM([])

    def fake_chunker(size, overlap):
        assert size > overlap
        return object()

    def fake_embedder(model):
        assert model
        return object()

    def fake_paper_reader(folder):
        assert folder
        return object()

    def fake_store(embedder):
        assert embedder is not None
        class FakeStore:
            def __init__(self):
                self.reset_calls = 0

            def reset(self):
                self.reset_calls += 1

        store = FakeStore()
        stores.append(store)
        return store

    def fake_analyst(memory):
        assert isinstance(memory, AgentMemory)
        return NamedAgent("AnalystAgent")

    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setenv("GOOGLE_API_KEY", "test-key")
    stores = []
    monkeypatch.setattr(main, "create_llm", fake_create_llm)
    monkeypatch.setattr(main, "ArxivSource", lambda: object())
    monkeypatch.setattr(main, "RecursiveChunker", fake_chunker)
    monkeypatch.setattr(main, "GeminiEmbedder", fake_embedder)
    monkeypatch.setattr(main, "ChromaStore", fake_store)
    monkeypatch.setattr(main, "PaperReader", fake_paper_reader)
    monkeypatch.setattr(main, "AnalystAgent", fake_analyst)

    orchestrator, _, _ = main.build_pipeline({
        "llm": {"provider": "groq"},
        "search": {"sources": ["arxiv"]},
        "retrieval": {},
        "review": {},
    })

    assert [agent.name for agent in orchestrator.agents] == [
        "PlannerAgent",
        "SearchAgent",
        "ReaderAgent",
        "AnalystAgent",
        "WriterAgent",
        "CriticAgent",
    ]
    assert stores[0].reset_calls == 1


def test_pipeline_reports_agent_progress(monkeypatch):
    class FakeEventBus:
        def __init__(self):
            self.listeners = {}

        def subscribe(self, event_name, callback):
            self.listeners.setdefault(event_name, []).append(callback)

        def publish(self, event_name, data):
            for callback in self.listeners.get(event_name, []):
                callback(data)

        def get_history(self):
            return []

    class FakeOrchestrator:
        def __init__(self, event_bus):
            self.event_bus = event_bus

        def run(self, topic):
            assert topic == "test topic"
            self.event_bus.publish("agent_started", "PlannerAgent")
            self.event_bus.publish("agent_finished", "PlannerAgent")
            return []

    memory = AgentMemory()
    event_bus = FakeEventBus()

    def fake_build_pipeline(config):
        assert config == {}
        return FakeOrchestrator(event_bus), memory, event_bus

    monkeypatch.setattr(main, "build_pipeline", fake_build_pipeline)
    progress = []

    main.run_pipeline("test topic", config={}, progress_callback=progress.append)

    assert progress == ["PlannerAgent is working...", "PlannerAgent finished."]
