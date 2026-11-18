from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from Analysis.base_clusterer import BaseClusterer


class KMeansClusterer(BaseClusterer):
    """Groups papers with KMeans. Picks k automatically if not given."""

    def __init__(self, n_clusters=None, max_k=4):
        super().__init__()
        self.n_clusters = n_clusters
        self.max_k = max_k

    def _best_k(self, embeddings):
        best_k, best_score = 2, -1
        top = min(self.max_k, len(embeddings) - 1)
        for k in range(2, top + 1):
            labels = KMeans(n_clusters=k, random_state=42, n_init=10).fit_predict(embeddings)
            score = silhouette_score(embeddings, labels)
            if score > best_score:
                best_k, best_score = k, score
        return best_k

    def fit(self, embeddings):
        k = self.n_clusters or self._best_k(embeddings)
        self._labels = KMeans(n_clusters=k, random_state=42, n_init=10).fit_predict(embeddings)
        return self