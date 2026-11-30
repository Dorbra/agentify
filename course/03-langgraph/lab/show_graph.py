"""Print the Mermaid diagram of the explicit agent graph."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "ops-agent" / "src"))

from ops_agent.graph import build_explicit_graph  # noqa: E402
from ops_agent.scripted import ScriptedChatModel  # noqa: E402
from ops_agent.tools import READ_ONLY_TOOLS  # noqa: E402


def main() -> None:
    graph = build_explicit_graph(model=ScriptedChatModel(), tools=READ_ONLY_TOOLS)
    print(graph.get_graph().draw_mermaid())


if __name__ == "__main__":
    main()
