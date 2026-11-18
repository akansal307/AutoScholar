import os
import pymupdf
import requests
import arxiv
import hashlib
from dotenv import load_dotenv
from abc import ABC, abstractmethod
from Models.paper import Paper

load_dotenv()

class PaperFetchError(Exception):
    pass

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
                    paper_id=r.get_short_id(),
                    title=r.title,
                    authors=authors,
                    abstract=r.summary,
                    url=r.entry_id,                       # the paper's page
                    pdf_url=r.pdf_url,                    # the PDF itself
                    published=str(r.published.date()),
                    source="arxiv",
                    year=r.published.year,
                ))
            return papers
        except Exception as e:
            raise PaperFetchError("arXiv search failed: " + str(e))

class OpenAlexSource(BaseSource):
    URL = "https://api.openalex.org/works"

    def __init__(self, api_key=None):
        self._api_key = api_key or os.getenv("OPENALEX_API_KEY")

    # OpenAlex stores abstracts as {word: [positions]}, so we put the words back in order
    def _rebuild_abstract(self, inverted):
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

            papers.append(Paper(
                paper_id=item.get("id") or pdf_url,
                title=title,
                authors=authors,
                abstract=self._rebuild_abstract(item.get("abstract_inverted_index")),
                url=item.get("doi") or item.get("id") or pdf_url,
                pdf_url=pdf_url,
                published=item.get("publication_date"),
                source="openalex",
                year=item.get("publication_year"),
                citations=item.get("cited_by_count") or 0,
            ))
            if len(papers) == max_results:
                break
        return papers


class PaperReader:
    def __init__(self, folder="pdfs"):
        self._folder = folder
        os.makedirs(folder, exist_ok=True)

    def _pdf_path(self, paper):
        name = hashlib.md5(paper.pdf_url.encode()).hexdigest()
        return os.path.join(self._folder, name + ".pdf")

    def read_pages(self, paper):
        if not paper.pdf_url:
            raise PaperFetchError("No PDF link for " + paper.title)

        path = self._pdf_path(paper)
        if not os.path.exists(path):
            try:
                response = requests.get(paper.pdf_url, timeout=60)
                response.raise_for_status()
                if not response.content.startswith(b"%PDF"):
                    raise ValueError("the link did not return a PDF")
            except Exception as e:
                raise PaperFetchError("Could not download " + paper.title + ": " + str(e))
            with open(path, "wb") as f:
                f.write(response.content)
        paper.pdf_path = path                 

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
