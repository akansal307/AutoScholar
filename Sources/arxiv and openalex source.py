import os
import pymupdf
import requests
import arxiv
import hashlib
from dotenv import load_dotenv
from abc import ABC, abstractmethod
from dataclasses import dataclass
load_dotenv()
class PaperFetchError(Exception):
    pass
@dataclass
class Paper:
    title: str
    authors: list
    abstract: str
    url: str
    full_text: str = ""
    year: int = 0
    citations: int = 0
    # these two functions handles duplicacy
    # two papers with the same title count as one (extra spaces and line breaks are ignored)
    def _key(self):
        return " ".join(self.title.lower().split())
    def __eq__(self, other):
        return self._key() == other._key()
    def __hash__(self):
        return hash(self._key())
class BaseSource(ABC):
    @abstractmethod
    def search(self, query, max_results=10):
        ...
class ArxivSource(BaseSource):
    def search(self, query, max_results=10):
        try:
            client = arxiv.Client()
            search = arxiv.Search(query=query, max_results=max_results)
            papers = []
            for r in client.results(search):
                authors = []
                for a in r.authors:
                    authors.append(a.name)
                papers.append(Paper(
                    title=r.title,
                    authors=authors,
                    abstract=r.summary,
                    url=r.pdf_url,
                    year= r.published.year
                ))
            return papers
        except Exception as e:
            raise PaperFetchError("arXiv search failed: " + str(e))

class OpenAlexSource(BaseSource):
    URL = "https://api.openalex.org/works"
    def __init__(self, api_key=None):
        self._api_key = api_key or os.getenv("OPENALEX_API_KEY")
    # openalex doesn't give abstract as normal text , so rebuild abstract gives helps to convert it into normal text.
    def _rebuild_abstract(self, inverted):
        # OpenAlex stores abstracts as {word: [positions]}, so we put the words back in order
        if not inverted:
            return ""
        words = {}
        for word, positions in inverted.items():
            for pos in positions:
                words[pos] = word
        ordered = []
        for i in sorted(words):
            ordered.append(words[i])
        return " ".join(ordered)

    def search(self, query, max_results=10):
        # we are checking two things: if papers full text is available and we asking for three extra papers incase provided pdf links doesn't open.
        params = {
            "search": query,
            "per-page": max_results * 3,      # ask for extra, because some have no PDF
            "filter": "has_fulltext:true",
        }
        if self._api_key:
            params["api_key"] = self._api_key

        try:
            response = requests.get(self.URL, params=params, timeout=30)
            response.raise_for_status()
        except Exception as e:
            raise PaperFetchError("OpenAlex search failed: " + str(e))

        papers = []
        # we are checking if extracted paper has title and name . this part acts as a strict filter.
        for item in response.json().get("results", []):
            title = item.get("title") or item.get("display_name")
            if not title:
                continue

            location = item.get("best_oa_location") or {}
            pdf_url = location.get("pdf_url")
            if not pdf_url:
                continue                       # skip papers with no direct PDF link

            authors = []
            for a in item.get("authorships", []):
                authors.append(a["author"]["display_name"])
            # this part appends correctly found papers info in papers list.
            papers.append(Paper(
                title=title,
                authors=authors,
                abstract=self._rebuild_abstract(item.get("abstract_inverted_index")),
                url=pdf_url,
                year=item.get("publication_year") or 0,
                citations=item.get("cited_by_count") or 0,
            ))
            if len(papers) == max_results:
                break
        return papers

class PaperReader:
    def __init__(self, folder="pdfs"):
        self._folder = folder
        # it creates a folder named pdf and exist_ok = true prevents from raising error if the folder already exists
        os.makedirs(folder, exist_ok=True)
    def _pdf_path(self, paper):
        name = hashlib.md5(paper.url.encode()).hexdigest()
        return os.path.join(self._folder, name + ".pdf")
    def read_pages(self, paper):
        path = self._pdf_path(paper)
        if not os.path.exists(path):
            try:
                response = requests.get(paper.url, timeout=60)
                response.raise_for_status()
                if not response.content.startswith(b"%PDF"):
                    raise ValueError("the link did not return a PDF")
            except Exception as e:
                raise PaperFetchError("Could not download " + paper.title + ": " + str(e))
            with open(path, "wb") as f:
                f.write(response.content)
        try:
            doc = pymupdf.open(path)
            pages = [page.get_text() for page in doc]
            doc.close()
        except Exception as e:
            os.remove(path)
            raise PaperFetchError("Could not read PDF for " + paper.title + ": " + str(e))
        return pages
    def read(self, paper):
        return "".join(self.read_pages(paper))

# if __name__ == "__main__":
#     source = ArxivSource()
#     papers = source.search("graph neural networks", max_results=2)
#     reader = PaperReader()
#     pages = reader.read_pages(papers[0])
#     print("Pages:", len(pages))
#     print(pages[0][:200])

#     oa = OpenAlexSource()
#     for p in oa.search("graph neural networks", max_results=3):
#         print(p.title, "| year:", p.year, "| citations:", p.citations)
#         print(p.url)
#     a = Paper("Deep Neural\nNetwork", [], "", "u1")
#     b = Paper("deep neural network", [], "", "u2")
#     print("Same paper?", a == b)
                                      

