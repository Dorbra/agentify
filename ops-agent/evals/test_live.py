"""Optional live eval against local Ollama. Not run in CI.

    OLLAMA_LIVE=1 OLLAMA_MODEL=qwen3:1.7b uv run pytest evals/test_live.py -q
"""

from __future__ import annotations

import os

import pytest

from ops_agent.agent import build_agent
from ops_agent.evals_lib import called_tools

pytestmark = pytest.mark.live

LIVE = os.getenv("OLLAMA_LIVE") == "1"


@pytest.mark.skipif(not LIVE, reason="set OLLAMA_LIVE=1 to call a local Ollama model")
def test_live_model_uses_the_ci_tool_for_a_public_repo():
    graph = build_agent()
    result = graph.invoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": "What is the CI status of langchain-ai/langgraph? Use the tool.",
                }
            ]
        }
    )
    assert "latest_ci_runs" in called_tools(result)
