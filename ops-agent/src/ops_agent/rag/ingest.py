"""Index local markdown runbooks into an in-process Chroma collection."""

from __future__ import annotations

import os
from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from ops_agent.paths import runbooks_dir
from ops_agent.rag.chunking import chunk_markdown
from ops_agent.rag.embeddings import LexicalEmbeddings, build_embeddings

os.environ.setdefault("ANONYMIZED_TELEMETRY", "FALSE")

_INDEX: Chroma | None = None


def load_runbook_documents(directory: Path | None = None) -> list[Document]:
    root = directory or runbooks_dir()
    documents: list[Document] = []
    if not root.is_dir():
        return documents
    for path in sorted(root.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        documents.extend(chunk_markdown(text, source=path.name))
    return documents


def build_index(
    documents: list[Document] | None = None,
    embeddings: Embeddings | None = None,
) -> Chroma:
    docs = documents if documents is not None else load_runbook_documents()
    embedder = embeddings or build_embeddings()
    if isinstance(embedder, LexicalEmbeddings):
        embedder.fit([doc.page_content for doc in docs])
    return Chroma.from_documents(
        documents=docs or [Document(page_content="No runbooks indexed.", metadata={"source": "none"})],
        embedding=embedder,
        collection_name="ops_runbooks",
    )


def get_index() -> Chroma:
    global _INDEX
    if _INDEX is None:
        _INDEX = build_index()
    return _INDEX


def reset_index() -> None:
    global _INDEX
    _INDEX = None


def search_documents(query: str, k: int = 3) -> list[dict[str, str | float]]:
    store = get_index()
    hits = store.similarity_search_with_score(query, k=max(1, min(k, 8)))
    results = []
    for document, score in hits:
        results.append(
            {
                "source": str(document.metadata.get("source", "")),
                "heading": str(document.metadata.get("heading", "")),
                "distance": float(score),
                "text": document.page_content,
            }
        )
    return results


def main() -> None:
    reset_index()
    documents = load_runbook_documents()
    mode = os.getenv("OPS_AGENT_EMBEDDINGS", "hash")
    print(f"indexed {len(documents)} chunks from {runbooks_dir()} with {mode} embeddings")
    sample = search_documents("CrashLoopBackOff", k=1)
    if sample:
        print(f"top hit for CrashLoopBackOff: {sample[0]['source']}")


if __name__ == "__main__":
    main()
