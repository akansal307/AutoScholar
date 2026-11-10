from abc import ABC, abstractmethod
from sources import ArxivSource, PaperReader, PaperFetchError , OpenAlexSource
from retrieval import RecursiveChunker, ChromaStore, GeminiEmbedder
# a common memory used by both search and reader agent
class SimpleMemory:
    def __init__(self):
        self._data = {}

    def set(self, key, value):
        self._data[key] = value

    def get(self, key):
        if key not in self._data:
            raise KeyError(key + " is not in memory")
        return self._data[key]

class BaseAgent(ABC):
    def __init__(self, name):
        self.name = name

    @abstractmethod
    def run(self, memory):
        ...

# Search agent
class SearchAgent(BaseAgent):
    def __init__(self, sources):
        super().__init__("Searcher")
        self._sources = sources

    def run(self, memory):
        questions = memory.get("sub_questions")

        found = {}                           # keeps one copy of each paper
        for question in questions:
            for source in self._sources:
                try:
                    results = source.search(question, max_results=3)
                except PaperFetchError as e:
                    print("A source failed, skipping it:", e)
                    continue
                for paper in results:
                    # if the same paper is found twice, keep the one with more citations
                    if paper not in found or paper.citations > found[paper].citations:
                        found[paper] = paper

        memory.set("papers", list(found.values()))
        print("SearchAgent found", len(found), "papers")

# Reader agent
class ReaderAgent(BaseAgent):
    def __init__(self, reader, chunker, store, max_chunks=None):
        super().__init__("Reader")
        self._reader = reader
        self._chunker = chunker
        self._store = store
        self._max_chunks = max_chunks

    def run(self, memory):
        papers = memory.get("papers")

        for paper in papers:
            name = " ".join(paper.title.split())      # remove line breaks from the title
            try:
                pages = self._reader.read_pages(paper)
            except PaperFetchError as e:
                print("Skipping a paper:", e)
                continue

            chunks,page_nos = self._chunker.split_pages(pages)
            if self._max_chunks:
                chunks = chunks[:self._max_chunks]
                page_nos = page_nos[:self._max_chunks]

            print("Storing", len(chunks), "chunks from:", name)
            self._store.add_chunks(name, chunks , page_nos)

        memory.set("vector_store", self._store)


# if __name__ == "__main__":
#     memory = SimpleMemory()
#     memory.set("sub_questions", ["graph neural networks"])

#     SearchAgent([OpenAlexSource(), ArxivSource()]).run(memory)

#     for p in memory.get("papers"):
#         print("-", p.title[:60], "| year:", p.year, "| citations:", p.citations)

#     store = ChromaStore(GeminiEmbedder())
#     ReaderAgent(PaperReader(), RecursiveChunker(), store, max_chunks=10).run(memory)

#     store = memory.get("vector_store")
#     for c in store.search("What methods are used?"):
#         print("\n---", c.paper[:60], "| page", c.page, "| chunk", c.chunk_no, "| distance", round(c.distance, 2), "---")
#         print(c.text[:300])
