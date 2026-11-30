"""The same agent loop written out as a StateGraph.

create_agent hides this graph. Building it once makes state, edges, and
checkpoints concrete. This is the module 03 lab and the capstone M2 graph.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from langchain_core.messages import SystemMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from ops_agent.agent import SYSTEM_PROMPT
from ops_agent.models import build_chat_model
from ops_agent.tools import READ_ONLY_TOOLS


def build_explicit_graph(model=None, tools=None, checkpointer=None):
    selected_tools = list(READ_ONLY_TOOLS if tools is None else tools)
    chat = model if model is not None else build_chat_model()

    def call_model(state: MessagesState):
        messages = list(state["messages"])
        if not messages or getattr(messages[0], "type", None) != "system":
            messages = [SystemMessage(content=SYSTEM_PROMPT), *messages]
        response = chat.bind_tools(selected_tools).invoke(messages)
        return {"messages": [response]}

    builder = StateGraph(MessagesState)
    builder.add_node("model", call_model)
    builder.add_node("tools", ToolNode(selected_tools))
    builder.add_edge(START, "model")
    builder.add_conditional_edges("model", tools_condition)
    builder.add_edge("tools", "model")
    return builder.compile(checkpointer=checkpointer)


def open_sqlite_saver(path: Path):
    """SQLite checkpointer for local threads. The caller owns the connection lifetime."""
    from langgraph.checkpoint.sqlite import SqliteSaver

    connection = sqlite3.connect(str(path), check_same_thread=False)
    return SqliteSaver(connection)


graph = build_explicit_graph()

# Re-exported so the checkpoint lab can import it from one place.
__all__ = ["InMemorySaver", "build_explicit_graph", "graph", "open_sqlite_saver"]
