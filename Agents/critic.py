import re

class CriticAgent:

    def __init__(self, review_threshold=0.6):
        self.review_threshold = review_threshold

        self.stopwords = {
            "the", "is", "are", "was", "were", "a", "an",
            "and", "or", "of", "to", "in", "on", "for",
            "with", "by", "this", "that", "these", "those",
            "it", "as", "at", "from", "be", "has", "have"
        }

    def clean_text(self, text):
        words = re.findall(r"\b[a-zA-Z0-9]+\b", text.lower())

        return {
            word for word in words
            if word not in self.stopwords
        }

    def verify_claim(self, claim, evidence):

        if not claim.strip():
            return {
                "claim": claim,
                "status": "needs_review",
                "matched_terms": [],
                "missing_terms": [],
                "reason": "The claim is empty."
            }

        if isinstance(evidence, str):
            evidence = [evidence]

        combined_evidence = " ".join(evidence)

        if not combined_evidence.strip():
            return {
                "claim": claim,
                "status": "unsupported",
                "matched_terms": [],
                "missing_terms": list(self.clean_text(claim)),
                "reason": "No supporting evidence was provided."
            }

        claim_terms = self.clean_text(claim)
        evidence_terms = self.clean_text(combined_evidence)

        matched_terms = claim_terms.intersection(evidence_terms)
        missing_terms = claim_terms - evidence_terms

        normalized_claim = " ".join(claim.lower().split())
        normalized_evidence = " ".join(combined_evidence.lower().split())

        if normalized_claim in normalized_evidence:
            status = "supported"
            reason = "The claim appears directly in the supplied evidence."

        elif not claim_terms:
            status = "needs_review"
            reason = "The claim contains no meaningful terms to compare."

        else:
            coverage = len(matched_terms) / len(claim_terms)

            if coverage >= self.review_threshold:
                status = "needs_review"
                reason = "Some claim terms appear in the evidence, but semantic support needs checking."
            else:
                status = "unsupported"
                reason = "Insufficient textual overlap with the supplied evidence."

        return {
            "claim": claim,
            "status": status,
            "matched_terms": sorted(matched_terms),
            "missing_terms": sorted(missing_terms),
            "reason": reason
        }

    def verify_claims(self, claims, evidence):

        results = []

        for claim in claims:
            result = self.verify_claim(claim, evidence)
            results.append(result)

        return results
