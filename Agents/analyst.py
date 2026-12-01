import numpy as np

from Agents.base_agent import BaseAgent
from Core.exceptions import AgentError
from Analysis.embedder import Embedder
from Analysis.kmeans_clusterer import KMeansClusterer
from Analysis.ranker import Ranker
from Analysis.cluster_map import ClusterMap


class AnalystAgent(BaseAgent):
    """Groups papers by theme, ranks them, and makes 2D map points."""

    MIN_PAPERS = 5    # below this, KMeans and UMAP are unreliable

    def __init__(self, memory, clusterer=None, ranker=None):
        super().__init__("AnalystAgent", memory)
        self._embedder = Embedder()
        self._clusterer = clusterer or KMeansClusterer()
        self._ranker = ranker or Ranker()
        self._map = ClusterMap()

    @staticmethod
    def _text_of(paper):
        # use the abstract; if it is empty (common in OpenAlex), use the title
        return (paper.abstract or "").strip() or paper.title

    def execute(self):
        papers = self.read("papers")
        topic = self.read("topic")
        n = len(papers)
        if n == 0:
            raise AgentError(self.name, "no papers to analyse")

        embeddings = np.asarray(self._embedder.encode([self._text_of(p) for p in papers]))
        topic_vec = np.asarray(self._embedder.encode([topic]))[0]

        if n < self.MIN_PAPERS:
            labels = np.zeros(n, dtype=int)      # one group, no map
            points = None
        else:
            labels = np.asarray(self._clusterer.fit(embeddings).labels)
            points = self._map.project(embeddings)

        scores = self._ranker.rank(topic_vec, embeddings, labels)

        clusters = {}
        for paper, label in zip(papers, labels):
            clusters.setdefault(int(label), []).append(paper.title)

        order = np.argsort(-scores)
        ranking = [{"title": papers[i].title,
                    "url": papers[i].url,
                    "cluster": int(labels[i]),
                    "score": float(scores[i])} for i in order]

        map_points = None
        if points is not None:
            map_points = [{"title": papers[i].title,
                           "cluster": int(labels[i]),
                           "x": float(points[i][0]),
                           "y": float(points[i][1])} for i in range(n)]

        self.write("clusters", clusters)
        self.write("ranking", ranking)
        self.write("map_points", map_points)
        return {"papers": n, "clusters": len(clusters)}