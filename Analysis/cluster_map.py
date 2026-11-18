import umap


class ClusterMap:
    """Squashes embeddings down to 2D points for plotting."""

    def __init__(self, n_neighbors=15):
        self.n_neighbors = n_neighbors

    def project(self, embeddings):
        n_neighbors = min(self.n_neighbors, len(embeddings) - 1)
        reducer = umap.UMAP(
            n_components=2,
            n_neighbors=n_neighbors,
            metric="cosine",
            random_state=42,
        )
        return reducer.fit_transform(embeddings)