"""Chat model factory. The lab default is local Ollama."""

from __future__ import annotations

import os


def build_chat_model():
    """Return the chat model selected by OPS_AGENT_PROVIDER.

    ollama (default) talks to a local Ollama server.
    scripted is a deterministic stand-in for tests and CI.
    bedrock is refused here so this repo never opens an AWS session.
    """
    provider = os.getenv("OPS_AGENT_PROVIDER", "ollama").strip().lower()
    if provider == "scripted":
        from ops_agent.scripted import ScriptedChatModel

        return ScriptedChatModel()
    if provider == "bedrock":
        raise RuntimeError(
            "Bedrock is not enabled in this lab. No AWS resources are created. "
            "Read course/09-aws-mapping for the one-line ChatBedrockConverse swap "
            "you would make later, in a work account, on purpose."
        )
    if provider != "ollama":
        raise RuntimeError(
            "OPS_AGENT_PROVIDER must be 'ollama' or 'scripted'. "
            "Hosted providers are out of scope for this lab."
        )
    from langchain_ollama import ChatOllama

    return ChatOllama(
        model=os.getenv("OLLAMA_MODEL", "qwen3:8b"),
        temperature=float(os.getenv("OLLAMA_TEMPERATURE", "0")),
        base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
        # Qwen3 thinks out loud by default. Tool calls are more reliable with it off.
        reasoning=False,
    )
