from sklearn.cluster import HDBSCAN
from Analysis.base_clusterer import BaseClusterer


class HDBSCANClusterer(BaseClusterer):
    """Groups papers by density. Finds the number of groups by itself."""

    def __init__(self, min_cluster_size=3):
        super().__init__()
        self.min_cluster_size = min_cluster_size

    def fit(self, embeddings):
        model = HDBSCAN(min_cluster_size=self.min_cluster_size, metric="cosine")
        self._labels = model.fit_predict(embeddings)
        return self