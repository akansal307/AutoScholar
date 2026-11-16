import time
from abc import ABC, abstractmethod
from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings
load_dotenv()
import chromadb
from dataclasses import dataclass
from langchain_text_splitters import RecursiveCharacterTextSplitter
import pymupdf
import os
from pathlib import Path
from dotenv import load_dotenv, dotenv_values

p = Path(__file__).resolve().parent.parent / "keys.env"   # or whatever you changed it to
print("Looking at:", p)
print("File exists:", p.exists())
print("Names inside file:", list(dotenv_values(p).keys()))
print("Loaded:", load_dotenv(p))
print("KEY FOUND:", bool(os.getenv("GOOGLE_API_KEY")))
class BaseEmbedder(ABC):
    @abstractmethod
    def embed_documents(self, texts: list) -> list:
        ...
    @abstractmethod
    def embed_query(self , text :str) -> list:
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
        raise RuntimeError("Gemini kept failing.")
    def embed_documents(self, texts):
        return self._with_retry(self._emb.embed_documents, texts)
    def embed_query(self, text):
        return self._with_retry(self._emb.embed_query, text)

# chromadb and chunks
@dataclass
class Chunk:
    text : str
    paper: str
    chunk_no: int
    distance: float = 0.0
    page: int = 0
class ChromaStore:
    def __init__(self, embedder):
        self._embedder = embedder
        client = chromadb.PersistentClient(path="chroma_db")
        self._collection = client.get_or_create_collection(
            name="papers_v4", metadata={"hnsw:space": "cosine"})
    def __len__(self):
        return self._collection.count()
    def add_chunks(self, paper, texts , pages = None):
        # work through the chunks 10 at a time
        for start in range(0, len(texts), 10):
            batch = texts[start:start + 10]
            # make an id and a label for every chunk in this batch
            ids = []
            metadatas = []
            for n in range(len(batch)):
                chunk_no = start + n
                ids.append(paper + "_" + str(chunk_no))
                page = pages[chunk_no] if pages else 0
                metadatas.append({"paper": paper, "chunk_no": chunk_no, "page": page})
            # skip this batch if all its chunks are already saved
            found = self._collection.get(ids=ids)
            if len(found["ids"]) == len(ids):
                continue
            vectors = self._embedder.embed_documents(batch)
            self._collection.upsert(
                ids=ids,
                documents=batch,
                embeddings=vectors,
                metadatas=metadatas,
            )
            print("Saved. Store now holds", len(self), "chunks", flush=True)
            time.sleep(15)
    def search(self, question, k=3):
        vector = self._embedder.embed_query(question)
        result = self._collection.query(query_embeddings=[vector], n_results=k)

        texts = result["documents"][0]
        distances = result["distances"][0]
        metas = result["metadatas"][0]

        chunks = []
        for i in range(len(texts)):
            chunks.append(Chunk(
                text=texts[i],
                paper=metas[i]["paper"],
                chunk_no=metas[i]["chunk_no"],
                distance=distances[i],
                page=metas[i].get("page", 0),
            ))
        return chunks

# chunker class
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
    def split_pages(self, pages):
        texts = []
        page_nos = []
        for page_no, page_text in enumerate(pages, start=1):
            for piece in self._splitter.split_text(page_text):
                texts.append(piece)
                page_nos.append(page_no)
        return texts, page_nos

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
