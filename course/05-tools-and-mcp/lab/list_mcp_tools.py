"""List tools on the local runbook MCP server and call one."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "ops-agent" / "src"))

from ops_agent.mcp_client import load_runbook_tools  # noqa: E402


def _text(result) -> str:
    if isinstance(result, str):
        return result
    if isinstance(result, list):
        parts = []
        for block in result:
            if isinstance(block, dict):
                parts.append(str(block.get("text", "")))
            else:
                parts.append(str(block))
        return "\n".join(parts)
    return str(result)


async def main() -> None:
    tools = await load_runbook_tools()
    for tool in tools:
        print(tool.name)
    lister = next(tool for tool in tools if tool.name == "list_runbook_titles")
    body = _text(await lister.ainvoke({}))
    if "crashloopbackoff.md" not in body:
        raise SystemExit("runbook list did not include crashloopbackoff.md")
    for line in body.splitlines():
        if "crashloopbackoff.md" in line:
            print(line)
            break


if __name__ == "__main__":
    asyncio.run(main())
