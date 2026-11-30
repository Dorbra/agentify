"""A tool call is JSON. This process runs it. No model required."""

from __future__ import annotations

import json
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[3] / "ops-agent" / "src"
sys.path.insert(0, str(SRC))

from ops_agent.tools.ci import latest_ci_runs_impl  # noqa: E402


def dispatch(call: dict) -> str:
    if call.get("name") != "latest_ci_runs":
        return "refused: unknown tool"
    args = call.get("args") or {}
    return latest_ci_runs_impl(str(args.get("repo", "")), int(args.get("limit", 5)))


def main() -> None:
    call = {
        "name": "latest_ci_runs",
        "args": {"repo": "langchain-ai/langgraph", "limit": 1},
    }
    print(json.dumps(call, indent=2))
    print(dispatch(call))
    print(dispatch({"name": "latest_ci_runs", "args": {"repo": "../etc/passwd"}}))


if __name__ == "__main__":
    main()
