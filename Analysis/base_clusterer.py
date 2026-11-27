from abc import ABC, abstractmethod


class BaseClusterer(ABC):
    """Template that every clusterer must follow."""

    def __init__(self):
        self._labels = None

    @abstractmethod
    def fit(self, embeddings):
        """Group the embeddings and store the group numbers."""

    @property
    def labels(self):
        if self._labels is None:
            raise ValueError("Call fit() first.")
        return self._labels