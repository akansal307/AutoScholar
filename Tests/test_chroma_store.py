import Rag.retrieval as retrieval
from Models.chunk import Chunk


class FakeCollection:
    def __init__(self):
        self.ids = set()
        self.upserts = []

    def count(self):
        return len(self.ids)

    def get(self, ids):
        return {"ids": [item_id for item_id in ids if item_id in self.ids]}

    def upsert(self, ids, documents, embeddings, metadatas):
        self.upserts.append({
            "ids": ids,
            "documents": documents,
            "embeddings": embeddings,
            "metadatas": metadatas,
        })
        self.ids.update(ids)


class FakeClient:
    def __init__(self):
        self.collection = None
        self.deleted = []

    def get_or_create_collection(self, name, metadata):
        if self.collection is None:
            self.collection = FakeCollection()
        return self.collection

    def delete_collection(self, name):
        self.deleted.append(name)
        self.collection = None


class FakeEmbedder:
    def __init__(self):
        self.batch_sizes = []

    def embed_documents(self, texts):
        self.batch_sizes.append(len(texts))
        return [[float(index)] for index, _ in enumerate(texts)]


def make_store(monkeypatch, embedder):
    client = FakeClient()
    monkeypatch.setattr(retrieval.chromadb, "PersistentClient", lambda path: client)
    return retrieval.ChromaStore(embedder), client


def test_reset_deletes_and_recreates_collection(monkeypatch):
    store, client = make_store(monkeypatch, FakeEmbedder())
    old_collection = client.collection
    old_collection.ids.add("old-chunk")

    store.reset()

    assert client.deleted == ["papers_v5"]
    assert len(store) == 0
    assert client.collection is not old_collection


def test_add_chunks_batches_embeddings_and_upserts_once(monkeypatch, capsys):
    embedder = FakeEmbedder()
    store, client = make_store(monkeypatch, embedder)
    monkeypatch.setattr(retrieval.time, "sleep", lambda _: None)
    chunks = [Chunk(str(index), 0, f"text {index}") for index in range(250)]

    store.add_chunks(chunks)

    assert embedder.batch_sizes == [100, 100, 50]
    assert len(client.collection.upserts) == 1
    assert len(client.collection.upserts[0]["ids"]) == 250
    assert capsys.readouterr().out.splitlines() == [
        "Saved 250 chunks. Store now holds 250 chunks"
    ]
