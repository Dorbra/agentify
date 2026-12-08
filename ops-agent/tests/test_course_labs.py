"""Run the deterministic course labs so the docs cannot drift from the code."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
LABS = [
    "course/01-llm-fundamentals/lab/approx_tokens.py",
    "course/01-llm-fundamentals/lab/schema_demo.py",
    "course/01-llm-fundamentals/lab/live_sample.py",
    "course/01b-harness-from-scratch/lab/run_harness.py",
    "course/03-langgraph/lab/show_graph.py",
    "course/03-langgraph/lab/checkpoint_demo.py",
    "course/04-rag-and-memory/lab/search_once.py",
    "course/05-tools-and-mcp/lab/list_mcp_tools.py",
    "course/06-observability/lab/tracing_check.py",
    "course/07-evals/lab/score_one.py",
    "course/08-production-llmops/lab/screen.py",
    "course/09-aws-mapping/lab/show_swap.py",
    "course/10-capstone/lab/milestones.py",
]


@pytest.mark.parametrize("relative", LABS)
def test_course_lab_exits_zero(relative):
    env = os.environ.copy()
    env["OPS_AGENT_EMBEDDINGS"] = "hash"
    env["OPS_AGENT_PROVIDER"] = "scripted"
    result = subprocess.run(
        [sys.executable, str(ROOT / relative)],
        cwd=ROOT / "ops-agent",
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
