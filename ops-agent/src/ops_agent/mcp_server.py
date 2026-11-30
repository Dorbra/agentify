"""Local MCP server: read-only access to the lab runbooks.

stdio is the transport. A host launches this file and speaks JSON-RPC on
stdin/stdout. Do not print to stdout; the protocol uses it.
"""

from __future__ import annotations

from pathlib import Path

from mcp.server import MCPServer

from ops_agent.paths import runbooks_dir

mcp = MCPServer("ops-runbooks")


def _root() -> Path:
    return runbooks_dir().resolve()


@mcp.tool()
def list_runbook_titles() -> str:
    """List local ops runbook file names and titles. Read-only."""
    root = _root()
    lines: list[str] = []
    for path in sorted(root.glob("*.md")):
        heading = ""
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("#"):
                heading = line.lstrip("#").strip()
                break
        lines.append(f"{path.name}: {heading}")
    return "\n".join(lines) if lines else "no runbooks found"


@mcp.tool()
def read_runbook(name: str) -> str:
    """Read one runbook by file name, such as crashloopbackoff.md. Read-only."""
    if not name or "/" in name or "\\" in name or ".." in name or not name.endswith(".md"):
        return "refused: name must be a single markdown file name"
    root = _root()
    path = (root / name).resolve()
    if path.parent != root or not path.is_file():
        return "refused: unknown runbook"
    return path.read_text(encoding="utf-8")[:4000]


if __name__ == "__main__":
    mcp.run()
