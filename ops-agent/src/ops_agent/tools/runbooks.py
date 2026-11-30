"""search_runbooks: RAG as a tool, with untrusted-document wrapping."""

from __future__ import annotations

import json

from ops_agent.guardrails import wrap_untrusted
from ops_agent.rag.ingest import search_documents


def search_runbooks_impl(query: str, k: int = 3) -> str:
    if not query or not query.strip():
        return "refused: query is empty"
    hits = search_documents(query.strip(), k=k)
    payload = []
    for hit in hits:
        payload.append(
            {
                "source": hit["source"],
                "heading": hit["heading"],
                "distance": hit["distance"],
                "text": hit["text"],
            }
        )
    rendered = json.dumps(payload)
    return wrap_untrusted(rendered)


def _as_tool():
    from langchain.tools import tool

    @tool
    def search_runbooks(query: str, k: int = 3) -> str:
        """Search local markdown runbooks. Returns source file names and passages. Read-only."""
        return search_runbooks_impl(query, k)

    return search_runbooks


search_runbooks = _as_tool()
