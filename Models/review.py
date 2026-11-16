class Review:
    """
    The verdict on one Claim.
    The reviewer agent checks a claim against the evidence
    and records here whether it holds up.
    """

    # the only verdicts allowed, so nobody types "Supported" or "supprted" by mistake
    SUPPORTED = "supported"
    CONTRADICTED = "contradicted"
    UNCLEAR = "unclear"

    def __init__(self, review_id, claim_id, verdict, reason="", evidence_chunk_ids=None):
        self.review_id = review_id          # unique id for this review
        self.claim_id = claim_id            # which Claim is being reviewed
        self.verdict = verdict              # supported / contradicted / unclear
        self.reason = reason                # short explanation of the verdict
        # list of chunk ids that back up the verdict
        if evidence_chunk_ids is None:
            evidence_chunk_ids = []
        self.evidence_chunk_ids = evidence_chunk_ids

    def is_supported(self):
        return self.verdict == Review.SUPPORTED

    def __str__(self):
        return f"Review({self.review_id}) for {self.claim_id}: {self.verdict}"