from Sources.arxiv_and_openalex.py import PaperFetchError
from Agents.base_agent import BaseAgent       # adjust to wherever Mansha's file lives
from Core.exceptions import AgentError

class SearchAgent(BaseAgent):
    def __init__(self, memory, sources):
        super().__init__("SearchAgent", memory)
        self._sources = sources              # e.g. [ArxivSource(), OpenAlexSource()]

    def execute(self):
        # TEMP: falls back to the topic until the Planner writes "sub_questions".
        # Once it exists, replace with: questions = self.read("sub_questions")
        questions = self.memory.get_or_default("sub_questions", [self.read("topic")])

        found = {}                           # one copy of each paper
        for question in questions:
            for source in self._sources:
                try:
                    results = source.search(question, max_results=3)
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
    def __init__(self, memory, reader, chunker, store, max_chunks=None):
        super().__init__("ReaderAgent", memory)
        self._reader = reader
        self._chunker = chunker
        self._store = store
        self._max_chunks = max_chunks

    def execute(self):
        papers = self.read("papers")

        stored = 0
        for paper in papers:
            name = " ".join(paper.title.split())      # remove line breaks from title
            try:
                pages = self._reader.read_pages(paper)
            except PaperFetchError as e:
                print("Skipping a paper:", e)
                continue

            chunks = self._chunker.split_pages(paper.paper_id, pages)   # list of Chunk objects
            if self._max_chunks:
                chunks = chunks[:self._max_chunks]

            print("Storing", len(chunks), "chunks from:", name)
            self._store.add_chunks(chunks)
            stored += 1

        if stored == 0:
            raise AgentError(self.name, "no paper could be read, vector store is empty")

        self.write("vector_store", self._store)
        return self._store
