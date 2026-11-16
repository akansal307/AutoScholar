# Models/claim.py
"""
    A single statement taken from a research paper,
    e.g. "Transformers beat LSTMs on translation tasks".
    """
class Claim:
    

    def __init__(self, claim_id, text, paper_id, chunk_id, confidence=0.0):
        self.claim_id = claim_id        # unique id for this claim
        self.text = text                # the claim itself, in plain words
        self.paper_id = paper_id        # which Paper it came from
        self.chunk_id = chunk_id        # which Chunk it was found in
        self.confidence = confidence    # how sure the agent is (0.0 to 1.0)

    def is_confident(self, threshold=0.7):
        # True if the agent is sure enough about this claim
        return self.confidence >= threshold

    def __str__(self):
        return f"Claim({self.claim_id}): {self.text} [{self.confidence:.2f}]" 

"""Paper is a whole paper, Chunk is a small piece of it, 
   and Claim is one idea pulled out of a chunk. 
   The analysis agent will create Claims, and the reviewer will check them."""
