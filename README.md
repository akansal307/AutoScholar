# AutoScholar

A multi-agent research assistant written in Python with object-oriented design.
Give it a research topic and it finds papers on arXiv and OpenAlex, reads them, stores them in a
searchable vector database (RAG), writes a literature review from retrieved paper chunks, and
checks its claims against independently retrieved evidence.

> Status: work in progress. The end-to-end pipeline is connected; PDF extraction and retrieval
> quality still have known limitations.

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
Planner               -> sub-questions
  |
  v
SearchAgent           -> finds papers on arXiv and OpenAlex
  |
  v
ReaderAgent           -> downloads PDFs, splits text into chunks, embeds, stores in Chroma
  |
  v
Analyst               -> clusters and ranks papers
  |
  v
Writer                -> writes a review from retrieved chunks
  |
Critic                -> checks each claim against retrieved chunks
```

All agents share one memory object. Each agent reads some keys and writes others.

| Memory key | Written by | Contents |
|---|---|---|
| `sub_questions` | Planner | List of strings |
| `papers` | SearchAgent | List of `Paper` objects |
| `vector_store` | ReaderAgent | The `ChromaStore` holding all chunks |
| `review`, `claims` | WriterAgent | Review text and its cited claims |
| `critique` | CriticAgent | Claim verdicts and retrieved evidence |

## Retrieval modules (Person 2: Angel)

### Files

| File | Contents |
|---|---|
| `Sources/arxiv_and_openalex.py` | arXiv/OpenAlex sources and `PaperReader` |
| `Rag/retrieval.py` | Gemini embeddings, chunking, `Chunk`, and `ChromaStore` |
| `Agents/search_and_reader_agents.py` | `SearchAgent` and `ReaderAgent` |
| `Agents/writer.py` | Retrieves chunks and writes the review and cited claims |
| `Agents/critic.py` | Retrieves evidence per claim and records a verdict |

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

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

In VS Code, select the environment with **Ctrl+Shift+P** → **Python: Select
Interpreter** → choose `.venv\Scripts\python.exe`. If it is not listed, choose
**Enter interpreter path** and browse to that file.

The workspace enables pytest discovery from the `Tests` directory.

### API keys

The wrappers read API keys from the process environment. Set the key for the
provider you use before running the application or a live test:

```powershell
$env:GOOGLE_API_KEY = "<your Google AI API key>"
$env:GROQ_API_KEY = "<your Groq API key>"
```

Do not put keys in `config.yaml` or source code. The offline wrapper tests use
mock clients and make no API requests.

The default provider and provider-specific models are in `config.yaml`. Change
`llm.provider` to select the default, and edit `llm.models` to change model IDs.
The factory also accepts a provider name directly, such as `create_llm("groq")`.

Install the updated dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Testing the LLM wrapper

Run its offline tests; they use a fake client and make no API request:

```powershell
.\.venv\Scripts\python.exe -m pytest Tests\test_llm.py
```

For a live smoke test, set the API key for the provider selected in
`config.yaml`, then run:

```powershell
@'
from Core.factory import create_llm

llm = create_llm()
print(llm.generate("Reply with exactly: AutoScholar LLM ready"))
'@ | .\.venv\Scripts\python.exe -
```

## Tests

Run the automated test suite from the repository root:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

VS Code's Testing view is configured to discover the same tests.

## Running the full pipeline

The configured Groq writer and Gemini embedder both need keys in the process
environment. From PowerShell, set them and run a topic:

```powershell
$env:GROQ_API_KEY = "<your Groq API key>"
$env:GOOGLE_API_KEY = "<your Google AI API key>"
.\.venv\Scripts\python.exe main.py "graph neural networks for drug discovery"
```

The pipeline runs Planner → Search → Reader → Analyst → Writer → Critic and prints the
review, claim checks, and paper ranking. Writer and Critic retrieve relevant chunks from the
vector store; the Critic's verdicts are model-generated assessments, so review cited evidence
before relying on them. Search limits, review retrieval limits, PDF/chunk settings, and provider
models are configured in `config.yaml`.

The Streamlit app provides a chat-style interface with two modes: research a topic using the full
pipeline, or upload a text-based PDF for a plain-language, page-cited summary. Research mode
requires both the configured LLM key and `GOOGLE_API_KEY` for Gemini embeddings. PDF simplification
uses the configured LLM provider and does not use Gemini embeddings. Website URLs and scanned PDFs
are not supported yet.

```powershell
.\.venv\Scripts\python.exe -m streamlit run UI\app.py
```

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
| Unit tests | Partial |
| Chunk-size retrieval experiment | TODO |
| Connect to the team's `BaseAgent`, `AgentMemory`, `Orchestrator` | Done |
| Planner, Writer, Critic agents | Connected to the pipeline |
| Clustering and ranking | Connected to the pipeline |
| PDF simplification | Plain-language summaries with page citations |
| Dashboard | Chat-style research and PDF-simplification modes |

## Known limitations

- Only text is extracted from PDFs. Figures, tables and equations are not processed.
- Scanned PDFs that require OCR are not supported by the simplification mode yet.
- arXiv and OpenAlex are configured as paper sources.
- The embedding model is a preview model, so its behavior and limits may change.
- Very long runs can be slow because requests are paced to respect the API limits.

## Planned work

- Clean extracted PDF text and drop reference lists
- Add tests for the chunker, the source and the store
- Compare chunk sizes by retrieval quality (hit rate at k)
- Add a Semantic Scholar source for citation counts
- Improve extracted PDF text and evaluate retrieval quality
