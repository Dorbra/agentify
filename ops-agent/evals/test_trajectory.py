"""Offline trajectory eval.

The stand-in model routes with keyword rules. This file checks that the
agent loop honors that route for every row in dataset.jsonl. It does not
measure Qwen. Run evals/test_live.py with OLLAMA_LIVE=1 for that.
"""

from pathlib import Path

import pytest

from ops_agent.agent import build_agent
from ops_agent.evals_lib import called_tools, load_dataset
from ops_agent.scripted import ScriptedChatModel

CASES = load_dataset(Path(__file__).parent / "dataset.jsonl")


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_agent_follows_the_expected_tool(case):
    graph = build_agent(model=ScriptedChatModel())
    result = graph.invoke({"messages": [{"role": "user", "content": case["question"]}]})
    names = called_tools(result)
    expected = case["expected_tool"]
    if expected is None:
        assert names == []
    else:
        assert expected in names
        assert "rollout_restart" not in names
        tool_messages = [m for m in result["messages"] if m.type == "tool"]
        assert tool_messages, "the tool call was not executed"
        body = tool_messages[-1].content
        if not isinstance(body, str):
            body = str(body)
        assert not body.startswith("Error")
        assert "Traceback" not in body
