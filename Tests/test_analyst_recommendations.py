import numpy as np

import Agents.analyst as analyst_module
from Agents.analyst import AnalystAgent
from Core.memory import AgentMemory
from Models.paper import Paper


class FakeEmbedder:
    def encode(self, texts):
        return np.ones((len(texts), 2))


class FakeRanker:
    def rank(self, topic_embedding, embeddings, labels):
        return np.array([0.1, 0.9])


def test_ranking_preserves_paper_urls(monkeypatch):
    monkeypatch.setattr(analyst_module, "Embedder", FakeEmbedder)
    monkeypatch.setattr(analyst_module, "Ranker", FakeRanker)
    memory = AgentMemory()
    memory.set("topic", "graph research")
    memory.set("papers", [
        Paper(paper_id="paper-1", title="First paper", url="https://example.com/1"),
        Paper(paper_id="paper-2", title="Second paper", url="https://example.com/2"),
    ])

    AnalystAgent(memory).execute()
    ranking = memory.get("ranking")

    assert [(paper["title"], paper["url"]) for paper in ranking] == [
        ("Second paper", "https://example.com/2"),
        ("First paper", "https://example.com/1"),
    ]
