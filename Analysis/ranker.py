import numpy as np


class Ranker:
    """Scores papers so they can be put in order."""

    def relevance(self, topic_embedding, embeddings):
        topic = topic_embedding / np.linalg.norm(topic_embedding)
        papers = embeddings / np.linalg.norm(embeddings, axis=1, keepdims=True)
        return papers @ topic

    def centrality(self, embeddings, labels):
        scores = np.full(len(embeddings), np.nan)
        for group in set(labels):
            idx = np.where(labels == group)[0]
            if group == -1 or len(idx) < 2:
                continue
            members = embeddings[idx] / np.linalg.norm(embeddings[idx], axis=1, keepdims=True)
            centre = members.mean(axis=0)
            centre = centre / np.linalg.norm(centre)
            scores[idx] = members @ centre
        return scores

    @staticmethod
    def _normalize(scores):
        low, high = np.nanmin(scores), np.nanmax(scores)
        if high == low:
            return np.full(len(scores), 0.5)
        return (scores - low) / (high - low)

    def rank(self, topic_embedding, embeddings, labels,
             w_relevance=0.6, w_centrality=0.4):
        rel = self._normalize(self.relevance(topic_embedding, embeddings))
        cen = self._normalize(self.centrality(embeddings, labels))
        cen = np.where(np.isnan(cen), 0.5, cen)
        return w_relevance * rel + w_centrality * cen