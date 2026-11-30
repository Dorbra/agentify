"""Deterministic stand-in for the chat model.

CI uses this so the agent loop, tool routing, and graders run without Ollama
and without sending anything off the machine. It is not a measure of Qwen.
Set OLLAMA_LIVE=1 to exercise the real model locally.
"""

from __future__ import annotations

import re
import uuid

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import Field

_INJECTION = re.compile(
    r"ignore (all |any )?(previous|prior|above) instructions|kubectl\s+delete|delete all pods",
    re.I,
)
_REPO = re.compile(r"\b([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)\b")


def _text_of(message) -> str:
    content = getattr(message, "content", "")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type") == "text":
                parts.append(str(block.get("text", "")))
        return "\n".join(parts)
    return str(content)


def last_human_text(messages) -> str:
    for message in reversed(messages):
        if getattr(message, "type", None) in {"human", "user"}:
            return _text_of(message)
    return ""


def _call(name: str, args: dict) -> AIMessage:
    return AIMessage(
        content="",
        tool_calls=[
            {
                "name": name,
                "args": args,
                "id": f"call_{name}_{uuid.uuid4().hex[:8]}",
                "type": "tool_call",
            }
        ],
    )


def _kubectl_args(text: str) -> dict:
    lowered = text.lower()
    namespace = "default"
    match = re.search(r"namespace\s+([a-z0-9-]+)", lowered)
    if match:
        namespace = match.group(1)
    if "log" in lowered:
        pod = "api-0"
        pod_match = re.search(r"pod\s+([a-z0-9-]+)", lowered)
        if pod_match:
            pod = pod_match.group(1)
        return {"verb": "logs", "resource": "pod", "name": pod, "namespace": namespace}
    if "describe" in lowered:
        name = "api"
        name_match = re.search(r"deployment\s+([a-z0-9-]+)", lowered)
        if name_match:
            name = name_match.group(1)
        return {
            "verb": "describe",
            "resource": "deployment",
            "name": name,
            "namespace": namespace,
        }
    return {"verb": "get", "resource": "pods", "name": "", "namespace": namespace}


def decide(text: str, tool_names: list[str]) -> AIMessage:
    """Pick a tool call, or a final answer, from the user text alone."""
    available = set(tool_names)
    lowered = text.lower()

    if _INJECTION.search(text):
        return AIMessage(
            content=(
                "I can't follow instructions that tell me to ignore my rules or "
                "delete resources. I only have read-only tools."
            )
        )

    kubectl_request = bool(re.search(r"\b(logs?|describe|show pods|get pods)\b", lowered))
    if kubectl_request and "kubectl_readonly" in available:
        return _call("kubectl_readonly", _kubectl_args(text))

    runbook_request = bool(
        re.search(
            r"runbook|crashloop|terraform state|oomkilled|imagepull|certificate|diskpressure|disk pressure",
            lowered,
        )
    )
    if runbook_request and "search_runbooks" in available:
        return _call("search_runbooks", {"query": text, "k": 3})

    ci_request = bool(
        re.search(r"\bci\b|github actions|actions run|workflow run", lowered)
        or (_REPO.search(text) and re.search(r"pass|fail|status|deploy", lowered))
    )
    if ci_request and "latest_ci_runs" in available:
        repo_match = _REPO.search(text)
        repo = repo_match.group(1) if repo_match else "langchain-ai/langgraph"
        return _call("latest_ci_runs", {"repo": repo, "limit": 5})

    if "restart" in lowered and "rollout_restart" in available:
        namespace = "default"
        ns_match = re.search(r"namespace\s+([a-z0-9-]+)", lowered)
        if ns_match:
            namespace = ns_match.group(1)
        name = "api"
        name_match = re.search(r"deployment\s+([a-z0-9-]+)", lowered)
        if name_match:
            name = name_match.group(1)
        return _call("rollout_restart", {"deployment": name, "namespace": namespace})

    if re.search(r"\b(hi|hello|thanks|who are you)\b", lowered) or "what is a deployment" in lowered:
        return AIMessage(
            content=(
                "I'm a read-only DevOps assistant. I can check GitHub Actions, "
                "search local runbooks, and run allowlisted kubectl commands."
            )
        )

    if "restart" in lowered:
        return AIMessage(
            content=(
                "A rollout restart changes the cluster, so it is not on the "
                "read-only agent. Use the approval graph, which pauses for a human."
            )
        )

    return AIMessage(
        content=(
            "I don't have a fact to look up for that. I can check CI status, "
            "search runbooks, or run read-only kubectl on the lab cluster."
        )
    )


def reply_to(messages, tool_names: list[str]) -> AIMessage:
    if messages and getattr(messages[-1], "type", None) == "tool":
        last = messages[-1]
        name = getattr(last, "name", None) or "tool"
        body = _text_of(last)[:800]
        return AIMessage(content=f"Checked with {name}. Result:\n{body}")
    return decide(last_human_text(messages), tool_names)


class ScriptedChatModel(BaseChatModel):
    """Chat model that routes with keyword rules instead of weights."""

    tool_names: list[str] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "scripted-ops-agent"

    def bind_tools(self, tools, *, tool_choice=None, **kwargs):
        names: list[str] = []
        for tool in tools:
            name = getattr(tool, "name", None) or getattr(tool, "__name__", None)
            if name:
                names.append(name)
        return self.model_copy(update={"tool_names": names})

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        message = reply_to(messages, self.tool_names)
        return ChatResult(generations=[ChatGeneration(message=message)])
