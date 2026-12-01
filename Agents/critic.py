import json

from Agents.base_agent import BaseAgent
from Core.exceptions import AgentError
from Core.factory import create_llm
from LLMs.base_llm import BaseLLM


class CriticAgent(BaseAgent):
    """Checks each writer claim against chunks retrieved for that claim."""

    STATUSES = {"supported", "unsupported", "needs_review"}

    def __init__(self, memory, llm: BaseLLM | None = None, top_k=5):
        super().__init__("CriticAgent", memory)
        self._llm = llm if llm is not None else create_llm()
        self._top_k = top_k

    def execute(self):
        claims = self.read("claims")
        papers = self.read("papers")
        store = self.read("vector_store")
        paper_titles = {paper.paper_id: paper.title for paper in papers}
        critique = []

        for claim in claims:
            text = claim["text"]
            store_size = len(store)
            chunks = store.search(text, k=min(self._top_k, store_size))
            if not chunks:
                critique.append({
                    "claim": text,
                    "status": "unsupported",
                    "reason": "No supporting chunks were retrieved.",
                    "evidence": [],
                })
                continue

            evidence = []
            context = []
            for index, chunk in enumerate(chunks, start=1):
                reference = f"E{index}"
                item = {
                    "ref": reference,
                    "paper_id": chunk.paper_id,
                    "paper_title": paper_titles.get(chunk.paper_id, chunk.paper_id),
                    "chunk_index": chunk.index,
                    "page": chunk.page,
                    "text": chunk.text,
                }
                evidence.append(item)
                page = f", page {chunk.page}" if chunk.page is not None else ""
                context.append(
                    f"[{reference}] {item['paper_title']}, chunk {chunk.index}{page}:\n"
                    f"{chunk.text}"
                )

            prompt = (
                "Assess whether the claim is supported by the supplied paper chunks. "
                "Use only those chunks. Return valid JSON only, in this shape: "
                '{"status": "supported|unsupported|needs_review", '
                '"reason": "short explanation", "evidence_refs": ["E1"]}. '
                "Use needs_review when evidence is ambiguous. Only cite evidence "
                "labels that were supplied.\n\n"
                f"Claim: {text}\n\nEvidence:\n"
                + "\n\n".join(context)
            )
            response = self._llm.generate(prompt)
            try:
                verdict = json.loads(response)
            except (TypeError, json.JSONDecodeError) as error:
                raise AgentError(self.name, "LLM returned invalid JSON for a critique") from error

            if not isinstance(verdict, dict):
                raise AgentError(self.name, "LLM critique must be a JSON object")
            status = verdict.get("status")
            reason = verdict.get("reason")
            refs = verdict.get("evidence_refs")
            evidence_refs = {item["ref"] for item in evidence}
            if not isinstance(status, str) or status not in self.STATUSES:
                raise AgentError(self.name, f"LLM returned invalid critique status: {status!r}")
            if not isinstance(reason, str) or not reason.strip():
                raise AgentError(self.name, "LLM critique must include a reason")
            if (
                not isinstance(refs, list)
                or any(not isinstance(ref, str) or ref not in evidence_refs for ref in refs)
            ):
                raise AgentError(self.name, "LLM critique cited an unknown evidence label")
            if status == "supported" and not refs:
                raise AgentError(self.name, "supported claims must cite retrieved evidence")

            critique.append({
                "claim": text,
                "status": status,
                "reason": reason.strip(),
                "evidence": [
                    item for item in evidence if item["ref"] in refs
                ],
            })

        self.write("critique", critique)
        return critique
