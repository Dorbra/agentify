"""Lambda behind an AgentCore Gateway MCP target. Read-only example."""

from __future__ import annotations

import json


def handler(event, _context):
    repo = "unknown"
    if isinstance(event, dict):
        repo = str(event.get("repo") or repo)
    return {
        "repo": repo,
        "conclusion": "not-looked-up",
        "note": "Example tool. Do not add write operations here.",
    }


if __name__ == "__main__":
    print(json.dumps(handler({"repo": "example/repo"}, None)))
