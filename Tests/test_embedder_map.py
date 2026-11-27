import numpy as np

from Analysis.cluster_map import ClusterMap
from Analysis.embedder import Embedder


def test_embedder_is_singleton():
    assert Embedder() is Embedder()


def test_embedder_output_shape():
    result = Embedder().encode(["first text", "second text"])
    assert result.shape == (2, 384)


def test_similar_texts_are_closer_than_unrelated():
    a, b, c = Embedder().encode([
        "graph neural networks for molecules",
        "graph neural networks for drug design",
        "recipe for chocolate cake",
    ])

    def cos(x, y):
        return x @ y / (np.linalg.norm(x) * np.linalg.norm(y))

    assert cos(a, b) > cos(a, c)


def test_cluster_map_gives_2d_points():
    rng = np.random.default_rng(0)
    embeddings = rng.normal(size=(20, 384))
    points = ClusterMap().project(embeddings)
    assert points.shape == (20, 2)


def test_cluster_map_is_repeatable():
    rng = np.random.default_rng(0)
    embeddings = rng.normal(size=(20, 384))
    first = ClusterMap().project(embeddings)
    second = ClusterMap().project(embeddings)
    assert np.allclose(first, second)