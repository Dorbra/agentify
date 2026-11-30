import pytest

from ops_agent.mcp_client import load_runbook_tools
from ops_agent.mcp_server import list_runbook_titles, read_runbook


def test_server_functions_are_read_only():
    titles = list_runbook_titles()
    assert "crashloopbackoff.md" in titles
    assert "CrashLoopBackOff" in read_runbook("crashloopbackoff.md")
    assert read_runbook("../secrets.md").startswith("refused")
    assert read_runbook("nope.txt").startswith("refused")


@pytest.mark.asyncio
async def test_mcp_adapter_lists_local_tools():
    tools = await load_runbook_tools()
    names = {tool.name for tool in tools}
    assert {"list_runbook_titles", "read_runbook"} <= names
    lister = next(tool for tool in tools if tool.name == "list_runbook_titles")
    listed = await lister.ainvoke({})
    text = _as_text(listed)
    assert "crashloopbackoff.md" in text
    assert "CrashLoopBackOff" in text


def _as_text(result) -> str:
    if isinstance(result, str):
        return result
    if isinstance(result, list):
        parts = []
        for block in result:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict):
                parts.append(str(block.get("text", "")))
        return "\n".join(parts)
    return str(result)
