import numpy as np
import pytest

from Analysis.base_clusterer import BaseClusterer
from Analysis.hdbscan_clusterer import HDBSCANClusterer
from Analysis.kmeans_clusterer import KMeansClusterer


@pytest.fixture
def two_blobs():
    rng = np.random.default_rng(0)
    a = rng.normal(0, 0.1, (10, 5)) + np.array([5, 0, 0, 0, 0])
    b = rng.normal(0, 0.1, (10, 5)) + np.array([0, 5, 0, 0, 0])
    return np.vstack([a, b])


def test_base_clusterer_cannot_be_used_directly():
    with pytest.raises(TypeError):
        BaseClusterer()


def test_labels_before_fit_raises():
    with pytest.raises(ValueError):
        KMeansClusterer().labels


def test_kmeans_splits_two_blobs(two_blobs):
    labels = KMeansClusterer(n_clusters=2).fit(two_blobs).labels
    assert len(set(labels[:10])) == 1
    assert len(set(labels[10:])) == 1
    assert labels[0] != labels[10]


def test_kmeans_picks_k_automatically(two_blobs):
    labels = KMeansClusterer().fit(two_blobs).labels
    assert len(set(labels)) == 2


def test_hdbscan_finds_two_groups(two_blobs):
    labels = HDBSCANClusterer(min_cluster_size=3).fit(two_blobs).labels
    assert len(set(labels) - {-1}) == 2