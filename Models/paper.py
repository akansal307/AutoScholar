#paper.py defines what a research paper looks like inside your project.
#When Person 2’s search code finds a paper on arXiv, she fills in one Paper object with its title, authors, abstract and links.
#After that, every agent uses that same object instead of messy dictionaries.


from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Paper:
    paper_id: str
    title: str
    authors: list[str] = field(default_factory=list)
    abstract: str = ""
    url: str = ""
    pdf_url: Optional[str] = None
    published: Optional[str] = None
    source: str = ""            # "arxiv" or "semantic_scholar"
    pdf_path: Optional[str] = None
    cluster: Optional[int] = None
    score: Optional[float] = None
    citations: int = 0              # from OpenAlex; used to pick between duplicates
    year: Optional[int] = None

#two papers are the same if their titles match (ignoring capitals)

    def _key(self) -> str:
        # lowercase title with extra spaces removed, used to spot duplicates
        return " ".join(self.title.lower().split())

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Paper) and self._key() == other._key()
    
# needed so papers can be put in a set to remove duplicates
    def __hash__(self) -> int:
        return hash(self._key())

    def __repr__(self) -> str:
        return f"Paper({self.paper_id!r}, {self.title[:40]!r})"
