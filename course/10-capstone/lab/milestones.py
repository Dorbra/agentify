"""Checklist for the seven capstone milestones. No network, no cluster."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "ops-agent" / "src"
sys.path.insert(0, str(SRC))

from ops_agent.agent import graph as agent_graph  # noqa: E402
from ops_agent.evals_lib import load_dataset  # noqa: E402
from ops_agent.graph import graph as explicit_graph  # noqa: E402
from ops_agent.hitl import graph as approval_graph  # noqa: E402
from ops_agent.mcp_server import list_runbook_titles  # noqa: E402
from ops_agent.rag.ingest import reset_index, search_documents  # noqa: E402


def main() -> None:
    assert agent_graph is not None
    print("M1 agent graph: ok")
    assert explicit_graph is not None
    print("M2 explicit graph: ok")
    reset_index()
    hit = search_documents("CrashLoopBackOff", k=1)[0]["source"]
    if hit != "crashloopbackoff.md":
        raise SystemExit(f"M3 unexpected source: {hit}")
    print("M3 runbook hit: ok")
    titles = list_runbook_titles()
    if "crashloopbackoff.md" not in titles:
        raise SystemExit("M4 runbook server did not list the crashloop file")
    print("M4 mcp server: ok")
    assert approval_graph is not None
    print("M5 approval graph: ok")
    rows = load_dataset(ROOT / "ops-agent" / "evals" / "dataset.jsonl")
    if len(rows) < 15:
        raise SystemExit(f"M6 dataset too small: {len(rows)}")
    print("M6 dataset rows: ok")
    workflow = (ROOT / ".github" / "workflows" / "evals.yml").read_text(encoding="utf-8")
    if "ollama pull" in workflow:
        raise SystemExit("M7 workflow pulls a model; it should stay offline")
    if "pytest" not in workflow:
        raise SystemExit("M7 workflow does not run pytest")
    print("M7 workflow file: ok")


if __name__ == "__main__":
    main()
