import argparse
import os
import sys
from collections.abc import Callable, Mapping

from Agents.analyst import AnalystAgent
from Agents.critic import CriticAgent
from Agents.planner import PlannerAgent
from Agents.search_and_reader_agents import ReaderAgent, SearchAgent
from Agents.writer import WriterAgent
from Core.event_bus import EventBus
from Core.exceptions import AgentError, AutoScholarError, ConfigError
from Core.factory import create_llm, load_config
from Core.memory import AgentMemory
from Core.orchestrator import Orchestrator
from Rag.retrieval import ChromaStore, GeminiEmbedder, RecursiveChunker
from Sources.arxiv_and_openalex import ArxivSource, OpenAlexSource, PaperReader


def _section(config: Mapping[str, object], name: str) -> Mapping[str, object]:
    value = config.get(name, {})
    if not isinstance(value, Mapping):
        raise ConfigError(f"The '{name}' configuration must be a mapping.")
    return value


def _positive_int(settings: Mapping[str, object], key: str, default: int) -> int:
    value = settings.get(key, default)
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ConfigError(f"'{key}' must be a positive integer.")
    return value


def _validate_api_keys(config: Mapping[str, object]) -> None:
    llm_settings = _section(config, "llm")
    provider = llm_settings.get("provider")
    key_by_provider = {
        "gemini": "GOOGLE_API_KEY",
        "groq": "GROQ_API_KEY",
    }
    if not isinstance(provider, str) or provider.strip().lower() not in key_by_provider:
        raise ConfigError(f"Unsupported LLM provider: {provider!r}")

    required_keys = {"GOOGLE_API_KEY", key_by_provider[provider.strip().lower()]}
    missing_keys = sorted(key for key in required_keys if not os.getenv(key))
    if missing_keys:
        raise ConfigError(
            "Set the required environment variable(s): " + ", ".join(missing_keys)
        )


def build_pipeline(config: Mapping[str, object]):
    _validate_api_keys(config)
    search_config = _section(config, "search")
    retrieval_config = _section(config, "retrieval")
    review_config = _section(config, "review")

    source_names = search_config.get("sources", ["arxiv", "openalex"])
    if (
        not isinstance(source_names, list)
        or not source_names
        or any(not isinstance(source, str) for source in source_names)
    ):
        raise ConfigError("'search.sources' must be a non-empty list of source names.")

    source_factories = {
        "arxiv": ArxivSource,
        "openalex": OpenAlexSource,
    }
    sources = []
    for source_name in source_names:
        source_factory = source_factories.get(source_name.strip().lower())
        if source_factory is None:
            raise ConfigError(f"Unsupported paper source: {source_name!r}")
        sources.append(source_factory())

    max_results = _positive_int(
        search_config,
        "max_results_per_query",
        default=2,
    )
    chunk_size = _positive_int(retrieval_config, "chunk_size", default=2000)
    chunk_overlap = retrieval_config.get("chunk_overlap", 200)
    if (
        isinstance(chunk_overlap, bool)
        or not isinstance(chunk_overlap, int)
        or chunk_overlap < 0
        or chunk_overlap >= chunk_size
    ):
        raise ConfigError("'chunk_overlap' must be non-negative and smaller than chunk_size.")
    max_chunks = _positive_int(
        retrieval_config,
        "max_chunks_per_paper",
        default=10,
    )
    writer_top_k = _positive_int(review_config, "writer_top_k", default=6)
    critic_top_k = _positive_int(review_config, "critic_top_k", default=5)
    max_claims = _positive_int(review_config, "max_claims", default=5)
    embedding_model = retrieval_config.get(
        "embedding_model",
        "gemini-embedding-2-preview",
    )
    if not isinstance(embedding_model, str) or not embedding_model.strip():
        raise ConfigError("'embedding_model' must be a non-empty string.")
    pdf_cache_dir = retrieval_config.get("pdf_cache_dir", "pdfs")
    if not isinstance(pdf_cache_dir, str) or not pdf_cache_dir.strip():
        raise ConfigError("'pdf_cache_dir' must be a non-empty string.")

    memory = AgentMemory()
    event_bus = EventBus()
    orchestrator = Orchestrator(memory, event_bus)
    llm = create_llm(config=config)
    chunker = RecursiveChunker(size=chunk_size, overlap=chunk_overlap)
    store = ChromaStore(GeminiEmbedder(model=embedding_model))
    store.reset()

    orchestrator.add_agent(PlannerAgent(memory, llm=llm))
    orchestrator.add_agent(
        SearchAgent(memory, sources, max_results_per_query=max_results)
    )
    orchestrator.add_agent(
        ReaderAgent(
            memory,
            PaperReader(folder=pdf_cache_dir),
            chunker,
            store,
            max_chunks=max_chunks,
        )
    )
    orchestrator.add_agent(AnalystAgent(memory))
    orchestrator.add_agent(
        WriterAgent(memory, llm=llm, top_k=writer_top_k, max_claims=max_claims)
    )
    orchestrator.add_agent(CriticAgent(memory, llm=llm, top_k=critic_top_k))
    return orchestrator, memory, event_bus


def run_pipeline(
    topic: str,
    config: Mapping[str, object] | None = None,
    progress_callback: Callable[[str], None] | None = None,
) -> AgentMemory:
    if not topic.strip():
        raise ConfigError("Research topic must not be empty.")
    config = config if config is not None else load_config()
    orchestrator, memory, event_bus = build_pipeline(config)
    if progress_callback is not None:
        event_bus.subscribe(
            "agent_started",
            lambda name: progress_callback(f"{name} is working..."),
        )
        event_bus.subscribe(
            "agent_finished",
            lambda name: progress_callback(f"{name} finished."),
        )
    failed_agents = orchestrator.run(topic.strip())
    if failed_agents:
        failures = [
            f"{agent_name}: {message}"
            for event_name, event_data in event_bus.get_history()
            if event_name == "agent_failed"
            for agent_name, message in [event_data]
        ]
        raise AgentError("Orchestrator", "; ".join(failures))
    return memory


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Search papers and generate a chunk-grounded literature review."
    )
    parser.add_argument("topic", nargs="+", help="Research topic to investigate")
    args = parser.parse_args(argv)
    topic = " ".join(args.topic).strip()

    try:
        memory = run_pipeline(topic)
    except AutoScholarError as error:
        print(f"AutoScholar failed: {error}", file=sys.stderr)
        return 1

    review = memory.get("review")
    critique = memory.get("critique")
    print("\n=== Literature review ===\n")
    print(review)

    print("\n=== Review sources ===")
    for source in memory.get("writer_sources"):
        page = f", page {source['page']}" if source["page"] is not None else ""
        print(
            f"[{source['ref']}] {source['paper_title']}, "
            f"chunk {source['chunk_index']}{page}"
        )

    print("\n=== Critique ===")
    for item in critique:
        print(f"- {item['status']}: {item['claim']}")
        print(f"  {item['reason']}")
        for source in item["evidence"]:
            page = f", page {source['page']}" if source["page"] is not None else ""
            print(
                f"  Evidence: {source['paper_title']}, "
                f"chunk {source['chunk_index']}{page}"
            )

    print("\n=== Paper ranking ===")
    for rank, paper in enumerate(memory.get("ranking"), start=1):
        print(f"{rank}. {paper['title']} (score {paper['score']:.3f})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
