import re

class WriterAgent:

    def __init__(self):
        self.name = "WriterAgent"

    def extract_sentences(self, text):
        sentences = re.split(r'(?<=[.!?])\s+', text.strip())

        return [
            sentence.strip()
            for sentence in sentences
            if len(sentence.strip().split()) >= 5
        ]

    def generate_review(self, papers):

        if not papers:
            raise ValueError("No research papers provided.")

        review_parts = []
        claims = []
        references = []

        for index, paper in enumerate(papers, start=1):

            title = paper.get("title", "Untitled Paper")
            authors = paper.get("authors", "Unknown Authors")
            year = paper.get("year", "Unknown Year")
            abstract = paper.get("abstract", "")

            if not abstract.strip():
                continue

            sentences = self.extract_sentences(abstract)

            if not sentences:
                continue

            citation = f"[{index}]"

            paragraph = " ".join(sentences)

            review_parts.append(
                f"{paragraph} {citation}"
            )

            claims.append({
                "text": paragraph,
                "citation": citation,
                "evidence": abstract
            })

            references.append({
                "number": index,
                "title": title,
                "authors": authors,
                "year": year,
                "citation": citation
            })

        if not review_parts:
            raise ValueError("No usable paper abstracts found.")

        review = (
            "LITERATURE REVIEW\n\n"
            + "\n\n".join(review_parts)
            + "\n\nREFERENCES\n"
        )

        for reference in references:

            review += (
                f"\n{reference['citation']} "
                f"{reference['authors']} "
                f"({reference['year']}). "
                f"{reference['title']}."
            )

        return {
            "review": review,
            "claims": claims,
            "references": references
        }

    def verify_review(self, papers, critic):

        result = self.generate_review(papers)

        verified_claims = []

        for claim in result["claims"]:

            verification = critic.verify_claim(
                claim["text"],
                claim["evidence"]
            )

            verification["citation"] = claim["citation"]

            verified_claims.append(verification)

        result["verified_claims"] = verified_claims

        return result
