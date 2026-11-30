"""Index runbooks with the lexical embedder and print the top hit."""

from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "ops-agent" / "src"))
os.environ["OPS_AGENT_EMBEDDINGS"] = "hash"

from ops_agent.rag.ingest import reset_index  # noqa: E402
from ops_agent.tools.runbooks import search_runbooks_impl  # noqa: E402


def main() -> None:
    reset_index()
    rendered = search_runbooks_impl("pod status CrashLoopBackOff", k=1)
    print(rendered.splitlines()[0])
    for line in rendered.splitlines():
        if "crashloopbackoff.md" in line:
            print("source: crashloopbackoff.md")
            break
    else:
        print("source: missing")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
