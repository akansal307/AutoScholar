import json

from Agents.base_agent import BaseAgent
from Core.exceptions import AgentError
from Core.factory import create_llm
from LLMs.base_llm import BaseLLM


class WriterAgent(BaseAgent):
    """Writes a cited review using chunks retrieved for the research topic."""

    def __init__(self, memory, llm: BaseLLM | None = None, top_k=6, max_claims=5):
        super().__init__("WriterAgent", memory)
        self._llm = llm if llm is not None else create_llm()
        self._top_k = top_k
        self._max_claims = max_claims

    def execute(self):
        topic = self.read("topic")
        papers = self.read("papers")
        store = self.read("vector_store")
        store_size = len(store)
        if store_size == 0:
            raise AgentError(self.name, "the vector store is empty")
        chunks = store.search(topic, k=min(self._top_k, store_size))
        if not chunks:
            raise AgentError(self.name, "no retrieved chunks are available for the review")

        paper_titles = {paper.paper_id: paper.title for paper in papers}
        sources = []
        context = []
        for index, chunk in enumerate(chunks, start=1):
            reference = f"S{index}"
            source = {
                "ref": reference,
                "paper_id": chunk.paper_id,
                "paper_title": paper_titles.get(chunk.paper_id, chunk.paper_id),
                "chunk_index": chunk.index,
                "page": chunk.page,
                "text": chunk.text,
            }
            sources.append(source)
            page = f", page {chunk.page}" if chunk.page is not None else ""
            context.append(
                f"[{reference}] {source['paper_title']}, chunk {chunk.index}{page}:\n"
                f"{chunk.text}"
            )

        prompt = (
            "Write a concise literature review using only the supplied evidence. "
            "Cite factual statements with one or more exact source labels such as [S1]. "
            "Then list up to "
            f"{self._max_claims} factual claims from the review with their source labels. "
            "Return valid JSON only, in this shape: "
            '{"review": "review text", "claims": '
            '[{"text": "claim text", "sources": ["S1"]}]}.\n\n'
            f"Research topic: {topic}\n\nEvidence:\n"
            + "\n\n".join(context)
        )
        response = self._llm.generate(prompt)
        try:
            result = json.loads(response)
        except (TypeError, json.JSONDecodeError) as error:
            raise AgentError(self.name, "LLM returned invalid JSON for the review") from error

        review = result.get("review") if isinstance(result, dict) else None
        claims = result.get("claims") if isinstance(result, dict) else None
        if not isinstance(review, str) or not review.strip():
            raise AgentError(self.name, "LLM returned an empty review")
        if not isinstance(claims, list) or not claims:
            raise AgentError(self.name, "LLM returned no review claims")
        if len(claims) > self._max_claims:
            raise AgentError(self.name, "LLM returned more claims than requested")

        source_refs = {source["ref"] for source in sources}
        validated_claims = []
        for item in claims:
            if not isinstance(item, dict):
                raise AgentError(self.name, "each review claim must be an object")
            text = item.get("text")
            refs = item.get("sources")
            if not isinstance(text, str) or not text.strip():
                raise AgentError(self.name, "each review claim must have non-empty text")
            if (
                not isinstance(refs, list)
                or not refs
                or any(not isinstance(ref, str) or ref not in source_refs for ref in refs)
            ):
                raise AgentError(self.name, "review claims must cite retrieved source labels")
            validated_claims.append({"text": text.strip(), "sources": refs})

        self.write("review", review.strip())
        self.write("claims", validated_claims)
        self.write("writer_sources", sources)
        return {"review": review.strip(), "claims": validated_claims}
