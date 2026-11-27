from sentence_transformers import SentenceTransformer


class Embedder:
    """Loads the embedding model once and reuses it (Singleton)."""

    _instance = None

    def __new__(cls, model_name="all-MiniLM-L6-v2"):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._model = SentenceTransformer(model_name)
        return cls._instance

    def encode(self, texts):
        return self._model.encode(texts)