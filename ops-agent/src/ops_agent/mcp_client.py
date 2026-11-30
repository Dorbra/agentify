"""Load the local runbook MCP server as LangChain tools.

langchain.mcp.MCPAdapter is the current client (LangChain 1.4+). It is beta.
The older MultiServerMCPClient lives in langchain-mcp-adapters 0.3, which
pins the MCP Python SDK below 2, so this project does not install that package.
"""

from __future__ import annotations

from pathlib import Path

SERVER_PATH = Path(__file__).resolve().parent / "mcp_server.py"


async def load_runbook_tools(server: Path | None = None):
    from langchain.mcp import MCPAdapter

    target = server or SERVER_PATH
    async with MCPAdapter(target) as adapter:
        return await adapter.list_tools()
