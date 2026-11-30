"""Optional. One temperature-0 call if Ollama is up. Skips cleanly if it is not."""

from __future__ import annotations

import os
import sys
import urllib.request


def main() -> int:
    base = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    try:
        with urllib.request.urlopen(base + "/api/tags", timeout=2) as response:
            response.read()
    except Exception as exc:
        print(f"skipped: Ollama is not reachable at {base} ({exc})")
        return 0
    try:
        from langchain_ollama import ChatOllama
    except ImportError:
        print("skipped: install the ops-agent env before the live sample")
        return 0
    model = ChatOllama(
        model=os.getenv("OLLAMA_MODEL", "qwen3:8b"),
        temperature=0,
        base_url=base,
        reasoning=False,
    )
    message = model.invoke("Reply with the single word: pong")
    print(message.content)
    return 0


if __name__ == "__main__":
    sys.exit(main())
