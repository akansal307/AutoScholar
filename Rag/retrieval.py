import os
import time
from abc import ABC, abstractmethod
from pathlib import Path
import chromadb
from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from Models.chunk import Chunk
from Core.exceptions import LLMError

load_dotenv(Path(__file__).resolve().parent.parent / "keys.env")
class BaseEmbedder(ABC):
    @abstractmethod
    def embed_documents(self, texts: list) -> list:
        ...

    @abstractmethod
    def embed_query(self, text: str) -> list:
        ...

class GeminiEmbedder(BaseEmbedder):
    def __init__(self, model="gemini-embedding-2-preview", tries=5):
        self._emb = GoogleGenerativeAIEmbeddings(model=model)
        self._tries = tries

    def _with_retry(self, func, *args):
        for attempt in range(self._tries):
            try:
                return func(*args)
            except Exception as e:
                print(f"Gemini error: {str(e)[:150]}", flush=True)
                print("Waiting 60s for the limit to reset...", flush=True)
                time.sleep(60)
        raise LLMError("Gemini kept failing after " + str(self._tries) + " tries")

    def embed_documents(self, texts):
        return self._with_retry(self._emb.embed_documents, texts)

    def embed_query(self, text):
        return self._with_retry(self._emb.embed_query, text)


class ChromaStore:
    EMBED_BATCH_SIZE = 100

    def __init__(self, embedder):
        self._embedder = embedder
        self._client = chromadb.PersistentClient(path="chroma_db")
        self._collection_name = "papers_v5"
        self._collection = self._client.get_or_create_collection(
            name=self._collection_name, metadata={"hnsw:space": "cosine"})

    def __len__(self):
        return self._collection.count()

    def reset(self):
        self._client.delete_collection(name=self._collection_name)
        self._collection = self._client.get_or_create_collection(
            name=self._collection_name, metadata={"hnsw:space": "cosine"})

    def add_chunks(self, chunks):
        ids_to_save = []
        texts_to_save = []
        vectors_to_save = []
        metadatas_to_save = []

        for start in range(0, len(chunks), self.EMBED_BATCH_SIZE):
            batch = chunks[start:start + self.EMBED_BATCH_SIZE]
            ids = []
            metadatas = []
            for c in batch:
                ids.append(c.paper_id + "_" + str(c.index))
                # Chroma can't store None, so 0 means "page unknown"
                metadatas.append({
                    "paper_id": c.paper_id,
                    "index": c.index,
                    "page": c.page or 0,
                })

            # skip this batch if all its chunks are already saved
            found = self._collection.get(ids=ids)
            if len(found["ids"]) == len(ids):
                continue

            texts = [c.text for c in batch]
            vectors = self._embedder.embed_documents(texts)
            ids_to_save.extend(ids)
            texts_to_save.extend(texts)
            vectors_to_save.extend(vectors)
            metadatas_to_save.extend(metadatas)
            time.sleep(15)

        if ids_to_save:
            self._collection.upsert(
                ids=ids_to_save,
                documents=texts_to_save,
                embeddings=vectors_to_save,
                metadatas=metadatas_to_save,
            )
        print(
            f"Saved {len(ids_to_save)} chunks. Store now holds {len(self)} chunks",
            flush=True,
        )

    def search(self, question, k=3):
        # returns Chunk objects, most relevant first
        vector = self._embedder.embed_query(question)
        result = self._collection.query(query_embeddings=[vector], n_results=k)

        texts = result["documents"][0]
        metas = result["metadatas"][0]

        chunks = []
        for i in range(len(texts)):
            chunks.append(Chunk(
                paper_id=metas[i]["paper_id"],
                index=metas[i]["index"],
                text=texts[i],
                page=metas[i].get("page") or None,   # 0 goes back to None
            ))
        return chunks


class BaseChunker(ABC):
    @abstractmethod
    def split(self, text: str) -> list:
        ...


class RecursiveChunker(BaseChunker):
    def __init__(self, size=2000, overlap=200):
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=size, chunk_overlap=overlap)

    def split(self, text):
        return self._splitter.split_text(text)

    def split_pages(self, paper_id, pages):
        # returns a list of Chunk objects, numbered 0, 1, 2... across the whole paper
        chunks = []
        for page_no, page_text in enumerate(pages, start=1):
            for piece in self._splitter.split_text(page_text):
                chunks.append(Chunk(
                    paper_id=paper_id,
                    index=len(chunks),
                    text=piece,
                    page=page_no,
                ))
        return chunks

# ---------- Quick test ----------
# if __name__ == "__main__":
#     import pymupdf

#     doc = pymupdf.open("sample.pdf")
#     text = ""
#     for page in doc:
#         text += page.get_text()
#     doc.close()

#     chunker = RecursiveChunker()
#     texts = chunker.split(text)
#     print("Chunks:", len(texts))

#     store = ChromaStore(GeminiEmbedder())
#     store.add_chunks("sample.pdf", texts)

#     for c in store.search("What method do the authors propose?"):
#         print("\n---", c.paper, "chunk", c.chunk_no, "distance", round(c.distance, 2), "---")
#         print(c.text[:300])
# if __name__ == "__main__":
#     doc = pymupdf.open("sample.pdf")
#     pages = [page.get_text() for page in doc]
#     doc.close()

#     texts, page_nos = RecursiveChunker().split_pages(pages)
#     store = ChromaStore(GeminiEmbedder())
#     store.add_chunks("sample.pdf", texts, page_nos)

#     for c in store.search("What method do the authors propose?"):
#         print(c.paper, "page", c.page, "chunk", c.chunk_no)
