"""Run one scripted turn of the capstone agent."""

from __future__ import annotations

import os
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[3] / "ops-agent" / "src"
sys.path.insert(0, str(SRC))
os.environ.setdefault("OPS_AGENT_PROVIDER", "scripted")

from ops_agent.agent import build_agent  # noqa: E402
from ops_agent.scripted import ScriptedChatModel  # noqa: E402


def main() -> None:
    question = os.getenv(
        "OPS_AGENT_QUESTION",
        "What is the CI status of langchain-ai/langgraph?",
    )
    graph = build_agent(model=ScriptedChatModel())
    for step in graph.stream(
        {"messages": [{"role": "user", "content": question}]},
        stream_mode="values",
    ):
        step["messages"][-1].pretty_print()


if __name__ == "__main__":
    main()
