import pymupdf
import pytest

from Core.exceptions import AgentError
from Core.paper_simplifier import PaperSimplifier
from LLMs.base_llm import BaseLLM


class FakeLLM(BaseLLM):
    def __init__(self, responses):
        self.responses = list(responses)
        self.prompts = []

    def generate(self, prompt):
        self.prompts.append(prompt)
        return self.responses.pop(0)


def create_pdf(pages):
    document = pymupdf.open()
    for text in pages:
        page = document.new_page()
        page.insert_text((72, 72), text)
    pdf_bytes = document.tobytes()
    document.close()
    return pdf_bytes


def test_simplifies_uploaded_pdf_with_page_citations():
    llm = FakeLLM(["## Main idea\nThe method improves prediction [p. 1]."])
    simplifier = PaperSimplifier(llm=llm)

    summary = simplifier.simplify_pdf(
        create_pdf(["The paper introduces a method and evaluates prediction quality."]),
        filename="study.pdf",
    )

    assert "improves prediction" in summary
    assert "Page 1" in llm.prompts[0]
    assert "study.pdf" in llm.prompts[0]


def test_summarizes_long_pdf_in_chunks(monkeypatch):
    llm = FakeLLM([
        "The first method is evaluated [p. 1].",
        "The results show improvement [p. 2].",
        "## Findings\nThe method improves results [p. 1] [p. 2].",
    ])
    simplifier = PaperSimplifier(llm=llm)
    monkeypatch.setattr(PaperSimplifier, "DIRECT_INPUT_LIMIT", 1)
    monkeypatch.setattr(PaperSimplifier, "MAP_INPUT_LIMIT", 1)

    summary = simplifier.simplify_pdf(
        create_pdf(["The paper introduces a method.", "The results show improvement."]),
        filename="study.pdf",
    )

    assert "Findings" in summary
    assert len(llm.prompts) == 3
    assert "[Page 1]" in llm.prompts[0]
    assert "[Page 2]" in llm.prompts[1]


def test_rejects_pdf_without_extractable_text():
    with pytest.raises(AgentError, match="no extractable text"):
        PaperSimplifier(llm=FakeLLM([])).simplify_pdf(create_pdf([""]))


@pytest.mark.parametrize(
    ("response", "error"),
    [
        ("A summary without references.", "omitted page citations"),
        ("A summary citing [p. 2].", "page not present"),
    ],
)
def test_rejects_missing_or_invalid_page_citations(response, error):
    with pytest.raises(AgentError, match=error):
        PaperSimplifier(llm=FakeLLM([response])).simplify_pdf(
            create_pdf(["One page of paper text."])
        )
