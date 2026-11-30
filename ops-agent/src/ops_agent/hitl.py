"""Human approval before the one write this lab allows: a Deployment restart."""

from __future__ import annotations

from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langgraph.checkpoint.memory import InMemorySaver

from ops_agent.agent import SYSTEM_PROMPT
from ops_agent.models import build_chat_model
from ops_agent.tools import READ_ONLY_TOOLS, rollout_restart


def build_approval_graph(model=None, checkpointer=None):
    """Pause when the model calls rollout_restart. Read-only tools do not pause."""
    saver = InMemorySaver() if checkpointer is None else checkpointer
    return create_agent(
        model if model is not None else build_chat_model(),
        tools=[*READ_ONLY_TOOLS, rollout_restart],
        system_prompt=(
            SYSTEM_PROMPT
            + " A rollout restart changes the cluster and must wait for human approval."
        ),
        middleware=[
            HumanInTheLoopMiddleware(
                interrupt_on={
                    "rollout_restart": {"allowed_decisions": ["approve", "reject"]},
                },
            )
        ],
        checkpointer=saver,
    )


graph = build_approval_graph()
