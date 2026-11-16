#A research paper is far too long to hand to the AI in one go. It costs a lot of tokens, and the AI can lose track of details. 
#So Person 2’s code cuts each paper’s text into small pieces of a few hundred words, and each piece is a Chunk. This is the “chunk” step of RAG (chunk, embed, retrieve).
#Later, when the Writer or Critic needs evidence, the system searches through the chunks and pulls out only the few most relevant ones. The Critic checks a claim by looking at those chunks,
#so a Chunk is also the proof that a claim is true.

from dataclasses import dataclass


@dataclass
class Chunk:
    paper_id: str       # which paper this text came from
    index: int          # position of this chunk in the paper (0, 1, 2...)
    text: str           # the actual piece of text
    page: int = None    # page number in the pdf, if we know it

    # len(chunk) gives the number of characters in the text
    def __len__(self):
        return len(self.text)

    def __repr__(self):
        return "Chunk(" + self.paper_id + ", #" + str(self.index) + ")"