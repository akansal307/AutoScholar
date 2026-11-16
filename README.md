# AutoScholar

A multi-agent research assistant written in Python with object-oriented design.
Give it a research topic and it finds papers on arXiv, reads them, stores them in a searchable
vector database (RAG), and (when all parts are connected) writes a literature review in which every
claim is checked against the real paper text.

> Status: work in progress. The retrieval part (search, reading, chunking, embeddings, vector store)
> is working. Sections marked **TODO** belong to other team members.

## Team

| Role | Member | Responsibility |
|---|---|---|
| Person 1 | Mansha | Core architecture: base classes, Orchestrator, shared memory, LLM wrapper |
| Person 2 | Angel | Data and retrieval: paper search, PDF reading, chunking, embeddings, vector store |
| Person 3 | Rumani | ML and experiments: clustering, ranking, evaluation |
| Person 4 | Vidhi Arora | Planner, Writer and Critic agents, dashboard, report |

## How it works

```
Topic
  |
  v
Planner (TODO)        -> sub-questions
  |
  v
SearchAgent           -> finds papers on arXiv and OpenAlex
  |
  v
ReaderAgent           -> downloads PDFs, splits text into chunks, embeds, stores in Chroma
  |
  v
Analyst (TODO)        -> clusters and ranks papers
  |
  v
Writer / Critic (TODO) -> write a review and check each claim against retrieved chunks
```

All agents share one memory object. Each agent reads some keys and writes others.

| Memory key | Written by | Contents |
|---|---|---|
| `sub_questions` | Planner | List of strings |
| `papers` | SearchAgent | List of `Paper` objects |
| `vector_store` | ReaderAgent | The `ChromaStore` holding all chunks |

## Retrieval modules (Person 2: Angel)

### Files

| File | Contents |
|---|---|
| `files/sources.py` | `PaperFetchError`, `Paper`, `BaseSource`, `ArxivSource`, `PaperReader` , `OpenAlexSource` |
| `files/retrieval.py` | `BaseEmbedder`, `GeminiEmbedder`, `BaseChunker`, `RecursiveChunker`, `Chunk`, `ChromaStore` |
| `files/agents_p2.py` | `SearchAgent`, `ReaderAgent` (plus temporary stand-ins for the team's `BaseAgent` and memory) |

### Classes

| Class | What it does |
|---|---|
| `Paper` | Holds a paper's title, authors, abstract, PDF link and text. Two papers with the same title are treated as equal, so duplicates can be removed with a `set` |
| `BaseSource` | Abstract class: every paper source must implement `search(query, max_results)` |
| `ArxivSource` | Finds papers on arXiv and returns `Paper` objects |
| `OpenAlexSource`| Finds papers on the OpenAlex API, untangles their scrambled abstracts, and returns Paper objects with download links |
| `PaperReader` | Downloads a paper's PDF (cached in the `pdfs/` folder) and returns its text |
| `BaseEmbedder` | Abstract class: `embed_documents(texts)` and `embed_query(text)` |
| `GeminiEmbedder` | Embeddings through the Gemini API, with automatic retry when the quota is exceeded |
| `BaseChunker` | Abstract class: `split(text)` |
| `RecursiveChunker` | Splits text into chunks at natural boundaries (wraps LangChain's `RecursiveCharacterTextSplitter`) |
| `Chunk` | One search result: text, paper title, chunk number, page and distance |
| `ChromaStore` | Saves chunks and their embeddings in Chroma in small batches, skips chunks that are already saved, and searches by meaning |
| `SearchAgent` | Reads `sub_questions` from memory, searches every source, removes duplicates, writes `papers` |
| `ReaderAgent` | Reads `papers` from memory, chunks and stores each paper, writes `vector_store` |

### OOP concepts used

| Concept | Where |
|---|---|
| Abstraction | `BaseSource`, `BaseEmbedder`, `BaseChunker`, `BaseAgent` |
| Inheritance | `ArxivSource`, `GeminiEmbedder`, `RecursiveChunker`, the agents |
| Polymorphism | Any source, embedder or chunker can be swapped without changing the code that uses it |
| Encapsulation | Internal attributes and helpers with a leading underscore (`_collection`, `_with_retry`, `_pdf_path`) |
| Composition | `ReaderAgent` has a reader, a chunker and a store; `ChromaStore` has an embedder |
| Adapter pattern | LangChain components are hidden inside our own classes |
| Dataclasses | `Paper`, `Chunk` |
| Dunder methods | `Paper.__eq__`, `Paper.__hash__`, `ChromaStore.__len__` |
| Custom exception | `PaperFetchError` |
| Context management and file handling | `with open(...)` when saving PDFs |

## Setup

Requires Python 3.10 to 3.12.

```bash
# 1. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate            # Windows
# source venv/bin/activate       # macOS / Linux

# 2. Install packages (always use python -m pip)
python -m pip install -r requirements.txt
```

`requirements.txt` should contain:

```
arxiv
pymupdf
requests
chromadb
python-dotenv
langchain-text-splitters
langchain-google-genai
```

### API key

Create a file named `.env` in the project folder (never commit it):

```
GOOGLE_API_KEY=your_key_here
```

Make sure `.gitignore` contains:

```
.env
venv/
chroma_db/
pdfs/
__pycache__/
```

Each team member should use their own key.

## Running

Run each file directly to test it:

```bash
python files\sources.py        # fetch 2 papers and read one PDF (no API key needed)
python files\retrieval.py      # chunk sample.pdf, store it, and search
python files\agents_p2.py      # full flow: search papers, read, store, search
```

The test in `agents_p2.py` stores only the first 10 chunks per paper (`max_chunks=10`) to save API quota.
Remove that limit to store full papers.

## Notes on the Gemini API quota

The embedding model has per-minute and per-day request limits. To stay within them:

- Chunks are sent in batches of 10, with a 15-second pause between batches.
- On a quota error, `GeminiEmbedder` waits 60 seconds and retries.
- Chunks that are already stored are skipped, so rerunning costs nothing.
- If you change the chunk size, the embedding model or the collection name, delete the `chroma_db/` folder
  so old vectors are not mixed with new ones.
- Never mix embeddings from different models in one collection.

## Project status

| Item | Status |
|---|---|
| arXiv search and PDF download | Done |
| Chunking, Gemini embeddings, Chroma store and search | Done |
| `SearchAgent` and `ReaderAgent` | Done (test runs end to end) |
| Page numbers stored with each chunk (for citations) | Added, to be verified |
| PDF text cleaning (headers, references) | TODO |
| Unit tests | TODO |
| Chunk-size retrieval experiment | TODO |
| Connect to the team's `BaseAgent`, `AgentMemory`, `Orchestrator` | TODO |
| Planner, Writer, Critic agents | TODO (Vidhi) |
| Clustering and ranking | TODO (Rumani) |
| Dashboard | TODO (Vidhi) |

## Known limitations

- Only text is extracted from PDFs. Figures, tables and equations are not processed.
- Only arXiv is used as a paper source for now.
- The embedding model is a preview model, so its behavior and limits may change.
- Very long runs can be slow because requests are paced to respect the API limits.

## Planned work

- Clean extracted PDF text and drop reference lists
- Add tests for the chunker, the source and the store
- Compare chunk sizes by retrieval quality (hit rate at k)
- Add a Semantic Scholar source for citation counts
- Replace the temporary agent and memory classes with the team's shared ones
