import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from Sources.arxiv_and_openalex import PaperFetchError
from Agents.base_agent import BaseAgent       # adjust to wherever Mansha's file lives
from Core.exceptions import AgentError


class SearchAgent(BaseAgent):
    # Unchanged from your version.
    def __init__(self, memory, sources, max_results_per_query=3):
        super().__init__("SearchAgent", memory)
        self._sources = sources              # e.g. [ArxivSource(), OpenAlexSource()]
        self._max_results_per_query = max_results_per_query

    def execute(self):
        questions = self.read("sub_questions")

        found = {}                           # one copy of each paper
        for question in questions:
            for source in self._sources:
                try:
                    results = source.search(
                        question,
                        max_results=self._max_results_per_query,
                    )
                except PaperFetchError as e:
                    print("A source failed, skipping it:", e)
                    continue
                for paper in results:
                    # same paper found twice: keep the one with more citations
                    if paper not in found or paper.citations > found[paper].citations:
                        found[paper] = paper

        papers = list(found.values())
        if not papers:
            raise AgentError(self.name, "no papers found for any sub-question")

        self.write("papers", papers)
        print("SearchAgent found", len(papers), "papers")
        return papers


class ReaderAgent(BaseAgent):
    EMBED_BATCH = 100   # chunks sent to the store per call

    def __init__(self, memory, reader, chunker, store, max_chunks=None, max_workers=4):
        super().__init__("ReaderAgent", memory)
        self._reader = reader
        self._chunker = chunker
        self._store = store
        self._max_chunks = max_chunks
        self._max_workers = max_workers      # set to 1 to get the old one-by-one behaviour

    def _read_one(self, paper):
        """Download, parse and chunk ONE paper. Runs in a worker thread."""
        name = " ".join(paper.title.split())      # remove line breaks from title
        try:
            pages = self._reader.read_pages(paper)
            chunks = self._chunker.split_pages(paper.paper_id, pages)   # list of Chunk objects
        except PaperFetchError as e:
            print("Skipping a paper:", e)
            return name, None
        except Exception as e:                    # e.g. a broken PDF should not kill the whole run
            print("Skipping a paper (unexpected error):", name, "-", e)
            return name, None

        if self._max_chunks:
            chunks = chunks[:self._max_chunks]
        return name, chunks

    def execute(self):
        papers = self.read("papers")

        # 1) Download + parse + chunk all papers at the same time.
        started = time.perf_counter()
        results = {}
        with ThreadPoolExecutor(max_workers=self._max_workers) as pool:
            futures = {pool.submit(self._read_one, p): i for i, p in enumerate(papers)}
            for future in as_completed(futures):
                results[futures[future]] = future.result()
        print(f"ReaderAgent: downloaded and chunked in {time.perf_counter() - started:.1f}s")

        # 2) Collect chunks in the original paper order.
        all_chunks = []
        stored = 0
        for i in range(len(papers)):
            name, chunks = results[i]
            if not chunks:
                continue
            print("Storing", len(chunks), "chunks from:", name)
            all_chunks.extend(chunks)
            stored += 1

        if stored == 0:
            raise AgentError(self.name, "no paper could be read, vector store is empty")

        # 3) Embed and store in big batches, from this thread only
        #    (Chroma should not be written to from several threads).
        started = time.perf_counter()
        for i in range(0, len(all_chunks), self.EMBED_BATCH):
            self._store.add_chunks(all_chunks[i:i + self.EMBED_BATCH])
        print(f"ReaderAgent: embedded and stored {len(all_chunks)} chunks "
              f"in {time.perf_counter() - started:.1f}s")

        self.write("vector_store", self._store)
        return self._store