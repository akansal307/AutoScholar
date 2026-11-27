import numpy as np
import pytest

from Analysis.ranker import Ranker


def test_relevance_same_direction_is_one():
    topic = np.array([1.0, 0.0])
    papers = np.array([[3.0, 0.0]])
    assert Ranker().relevance(topic, papers)[0] == pytest.approx(1.0)


def test_relevance_unrelated_is_zero():
    topic = np.array([1.0, 0.0])
    papers = np.array([[0.0, 5.0]])
    assert Ranker().relevance(topic, papers)[0] == pytest.approx(0.0)


def test_relevance_matches_hand_example():
    topic = np.array([1.0, 2.0])
    papers = np.array([[2.0, 1.0]])
    assert Ranker().relevance(topic, papers)[0] == pytest.approx(0.8)


def test_centrality_centre_paper_scores_highest():
    embeddings = np.array([[2.0, 0.0], [0.0, 2.0], [2.0, 2.0]])
    labels = np.array([0, 0, 0])
    scores = Ranker().centrality(embeddings, labels)
    assert scores[2] == pytest.approx(1.0)
    assert scores[0] == pytest.approx(1 / np.sqrt(2))


def test_centrality_lone_paper_is_nan():
    embeddings = np.array([[1.0, 0.0], [0.0, 1.0], [0.0, 2.0]])
    labels = np.array([0, 1, 1])
    scores = Ranker().centrality(embeddings, labels)
    assert np.isnan(scores[0])


def test_centrality_noise_label_is_nan():
    embeddings = np.array([[1.0, 0.0], [0.0, 1.0]])
    labels = np.array([-1, -1])
    scores = Ranker().centrality(embeddings, labels)
    assert np.isnan(scores).all()


def test_normalize_matches_hand_example():
    result = Ranker._normalize(np.array([0.2, 0.5, 0.8]))
    assert result == pytest.approx([0.0, 0.5, 1.0])


def test_normalize_all_equal_gives_half():
    result = Ranker._normalize(np.array([0.4, 0.4, 0.4]))
    assert result == pytest.approx([0.5, 0.5, 0.5])


def test_rank_gives_one_score_per_paper_between_0_and_1():
    topic = np.array([1.0, 0.0])
    embeddings = np.array([[1.0, 0.0], [0.9, 0.1], [0.0, 1.0]])
    labels = np.array([0, 0, 1])
    scores = Ranker().rank(topic, embeddings, labels)
    assert len(scores) == 3
    assert ((scores >= 0) & (scores <= 1)).all()


def test_rank_puts_unrelated_paper_last():
    topic = np.array([1.0, 0.0])
    embeddings = np.array([[1.0, 0.0], [0.9, 0.1], [0.0, 1.0]])
    labels = np.array([0, 0, 1])
    scores = Ranker().rank(topic, embeddings, labels)
    assert np.argmin(scores) == 2