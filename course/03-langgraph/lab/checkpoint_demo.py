"""Two turns, one thread, in-memory checkpoint."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "ops-agent" / "src"))

from langgraph.checkpoint.memory import InMemorySaver  # noqa: E402

from ops_agent.graph import build_explicit_graph  # noqa: E402
from ops_agent.scripted import ScriptedChatModel  # noqa: E402
from ops_agent.tools import READ_ONLY_TOOLS  # noqa: E402


def main() -> None:
    graph = build_explicit_graph(
        model=ScriptedChatModel(),
        tools=READ_ONLY_TOOLS,
        checkpointer=InMemorySaver(),
    )
    config = {"configurable": {"thread_id": "module-03"}}
    graph.invoke({"messages": [{"role": "user", "content": "Hi, who are you?"}]}, config)
    second = graph.invoke(
        {"messages": [{"role": "user", "content": "Thanks, that's all"}]},
        config,
    )
    humans = [message for message in second["messages"] if message.type == "human"]
    print(f"turns: {len(humans)}")
    for message in humans:
        print(f"- {message.content}")


if __name__ == "__main__":
    main()
