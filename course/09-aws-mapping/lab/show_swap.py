"""Show the model swap and prove Bedrock is not constructed."""

from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "ops-agent" / "src"))

from ops_agent.models import build_chat_model  # noqa: E402


def main() -> None:
    print("lab provider: ollama")
    print('example: init_chat_model("ollama:qwen3:8b")')
    previous = os.environ.get("OPS_AGENT_PROVIDER")
    os.environ["OPS_AGENT_PROVIDER"] = "bedrock"
    try:
        build_chat_model()
    except RuntimeError as exc:
        if "not enabled" not in str(exc):
            raise
        print("bedrock: refused in this lab")
    else:
        raise SystemExit("bedrock client was constructed")
    finally:
        if previous is None:
            os.environ.pop("OPS_AGENT_PROVIDER", None)
        else:
            os.environ["OPS_AGENT_PROVIDER"] = previous


if __name__ == "__main__":
    main()
