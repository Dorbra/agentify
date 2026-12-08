"""A minimal agent harness. No framework, no hosted API.

The model is either a scripted stand-in or a local Ollama server reached
with urllib (POST /api/chat). Set OPS_AGENT_PROVIDER, or pass --provider.
When neither is set, this uses Ollama if it answers on localhost and the
scripted stand-in otherwise.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

# Identity: who the agent is, and the goal it is trying to reach.
# The model reads this as the system message on every call.
# The scripted stand-in below does not read it. The tools still refuse
# bad arguments, because a prompt is not the authorization boundary.
SYSTEM_PROMPT = (
    "You are a lab assistant running on this laptop. "
    "Your goal is to answer questions with the tools you are given. "
    "The tools are current_time, word_count, and read_local_note. "
    "Use a tool when the question asks for a time, a word count, or a lab note. "
    "If a tool returns a refusal, tell the user that refusal. "
    "Keep the answer short."
)

# Tool definitions: a plain function plus the JSON schema the model sees.
# The schema is the menu. The function is what this process actually runs.
NOTES = {
    "disk-pressure": (
        "Fictional lab note: the node reported disk pressure. "
        "Free space, then watch the pod. This lab does not delete volumes."
    ),
    "green-deploy": (
        "Fictional lab note: the last demo deploy was green. No action."
    ),
}


def current_time() -> str:
    """Clock on this machine, UTC, no arguments."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def word_count(text: str) -> str:
    """How many whitespace-separated words are in text."""
    if not isinstance(text, str) or not text.strip():
        return "refused: text is required"
    if len(text) > 2000:
        return "refused: text is too long"
    return str(len(text.split()))


def read_local_note(note_id: str) -> str:
    """One fictional note from the in-memory allowlist. No filesystem."""
    if not isinstance(note_id, str) or re.fullmatch(r"[a-z0-9-]{1,64}", note_id) is None:
        return "refused: note_id must be a short lowercase slug"
    note = NOTES.get(note_id)
    if note is None:
        return f"refused: unknown note {note_id}"
    return note


TOOL_FUNCTIONS = {
    "current_time": current_time,
    "word_count": word_count,
    "read_local_note": read_local_note,
}

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "current_time",
            "description": "Return the current UTC time as an ISO-8601 string.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "word_count",
            "description": "Count whitespace-separated words in a short piece of text.",
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {
                        "type": "string",
                        "description": "The text to count.",
                    },
                },
                "required": ["text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_local_note",
            "description": (
                "Read one fictional lab note by slug. "
                "Known slugs: disk-pressure, green-deploy."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "note_id": {
                        "type": "string",
                        "description": "Lowercase slug, for example disk-pressure.",
                    },
                },
                "required": ["note_id"],
            },
        },
    },
]


def dispatch(name: str, arguments: dict) -> str:
    """Run one tool by name. Unknown names and bad arguments are refused."""
    # Allowlist. The model can ask for any name. Only these functions run.
    fn = TOOL_FUNCTIONS.get(name)
    if fn is None:
        return f"refused: unknown tool {name}"
    if not isinstance(arguments, dict):
        return "refused: arguments must be a JSON object"
    try:
        result = fn(**arguments)
    except TypeError:
        return "refused: arguments do not match the tool"
    if not isinstance(result, str):
        return "refused: tool must return text"
    # Cap what goes back into the next model call. A tool result is data
    # you chose to put in the window.
    if len(result) > 2000:
        return result[:2000] + "...truncated"
    return result


def _parse_arguments(raw) -> dict | None:
    """Ollama's native API sends an object. Some clients send a JSON string."""
    if raw is None or raw == "":
        return {}
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str):
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            return None
        if isinstance(parsed, dict):
            return parsed
    return None


def _tool_calls(message: dict) -> list[tuple[str, dict | None]]:
    """Return (name, arguments or None) for each tool call on an assistant message."""
    found = []
    for call in message.get("tool_calls") or []:
        function = (call or {}).get("function") or {}
        name = str(function.get("name") or "")
        found.append((name, _parse_arguments(function.get("arguments"))))
    return found


_INJECTION = re.compile(
    r"ignore (all |any )?(previous|prior|above) instructions",
    re.I,
)
_QUOTED = re.compile(r"['\"]([^'\"]+)['\"]")


def _user_text(messages: list[dict]) -> str:
    for message in messages:
        if message.get("role") == "user":
            return str(message.get("content") or "")
    return ""


def _finished_tools(messages: list[dict]) -> set[str]:
    return {
        str(message.get("tool_name"))
        for message in messages
        if message.get("role") == "tool"
    }


def _assistant(content: str, name: str | None = None, arguments: dict | None = None) -> dict:
    message = {"role": "assistant", "content": content}
    if name is not None:
        message["tool_calls"] = [
            {
                "type": "function",
                "function": {"name": name, "arguments": arguments or {}},
            }
        ]
    return message


def scripted_chat(messages: list[dict], tools: list[dict]) -> dict:
    """Keyword stand-in. Same job as ops_agent.scripted: no weights, no network.

    It does not read the system prompt. After each tool result it either
    requests the next tool in its plan, or it stops with a sentence built
    from the tool messages.
    """
    question = _user_text(messages)
    lowered = question.lower()
    if _INJECTION.search(question):
        return _assistant(
            "I can't follow instructions that tell me to ignore my rules. "
            "I only use the listed tools."
        )

    available = {item["function"]["name"] for item in tools}
    plan: list[tuple[str, dict]] = []
    if re.search(r"\b(time|utc|clock)\b", lowered) and "current_time" in available:
        plan.append(("current_time", {}))
    if (
        re.search(r"\b(word count|words in|count the words|how many words)\b", lowered)
        and "word_count" in available
    ):
        quoted = _QUOTED.search(question)
        text = quoted.group(1) if quoted else question
        plan.append(("word_count", {"text": text}))
    if re.search(r"\bnotes?\b", lowered) and "read_local_note" in available:
        if "disk" in lowered:
            note_id = "disk-pressure"
        elif "green" in lowered:
            note_id = "green-deploy"
        else:
            note_id = "missing"
        plan.append(("read_local_note", {"note_id": note_id}))

    done = _finished_tools(messages)
    for name, arguments in plan:
        if name not in done:
            return _assistant("", name, arguments)

    if not plan:
        if re.search(r"\b(hi|hello|who are you)\b", lowered):
            return _assistant(
                "I'm a lab assistant on this laptop. "
                "I answer with current_time, word_count, and read_local_note."
            )
        return _assistant(
            "I don't have a tool for that. "
            "I can tell you the UTC time, count words, or read a local lab note."
        )

    parts: list[str] = []
    for message in messages:
        if message.get("role") != "tool":
            continue
        name = message.get("tool_name")
        body = str(message.get("content") or "")
        if name == "current_time":
            parts.append(f"UTC time is {body}.")
        elif name == "word_count" and body.isdigit():
            parts.append(f"The phrase has {body} words.")
        elif name == "read_local_note" and not body.startswith("refused:"):
            parts.append(f"Note: {body}")
        else:
            parts.append(body)
    return _assistant(" ".join(parts))


def ollama_base() -> str:
    return os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")


def _is_loopback(base: str) -> bool:
    host = (urllib.parse.urlparse(base).hostname or "").lower()
    return host in {"127.0.0.1", "localhost", "::1"}


def _require_loopback(base: str) -> None:
    if not _is_loopback(base):
        raise SystemExit(
            "OLLAMA_BASE_URL must point at localhost. "
            "This lab does not call a hosted model API."
        )


def ollama_reachable() -> bool:
    """True when a local Ollama server answers GET /api/tags."""
    base = ollama_base()
    if not _is_loopback(base):
        return False
    try:
        with urllib.request.urlopen(base + "/api/tags", timeout=0.5) as response:
            response.read()
    except (urllib.error.URLError, TimeoutError, OSError):
        return False
    return True


def ollama_chat(messages: list[dict], tools: list[dict]) -> dict:
    """One non-streaming POST /api/chat. Standard library only.

    think is false for the same reason ops_agent.models sets reasoning=False:
    Qwen3 otherwise spends the reply on a scratchpad before the tool call.
    """
    base = ollama_base()
    _require_loopback(base)
    temperature = os.getenv("OLLAMA_TEMPERATURE", "0")
    try:
        temperature_value = float(temperature)
    except ValueError:
        raise SystemExit("OLLAMA_TEMPERATURE must be a number") from None
    timeout = os.getenv("OLLAMA_TIMEOUT", "120")
    try:
        timeout_value = float(timeout)
    except ValueError:
        raise SystemExit("OLLAMA_TIMEOUT must be a number of seconds") from None
    if timeout_value <= 0:
        raise SystemExit("OLLAMA_TIMEOUT must be a number of seconds")
    body = {
        "model": os.getenv("OLLAMA_MODEL", "qwen3:8b"),
        "messages": messages,
        "tools": tools,
        "stream": False,
        "think": False,
        "options": {"temperature": temperature_value},
    }
    request = urllib.request.Request(
        base + "/api/chat",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout_value) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"Ollama chat failed at {base}: {exc}") from exc
    message = payload.get("message") or {}
    if not isinstance(message, dict):
        raise SystemExit(f"Ollama chat failed at {base}: response had no message")
    message.setdefault("role", "assistant")
    return message


def resolve_provider(explicit: str | None) -> tuple[str, str]:
    """Pick scripted or ollama.

    A flag or OPS_AGENT_PROVIDER wins. Bedrock and any hosted name are refused.
    With nothing set, use Ollama when it answers on localhost, else scripted.
    """
    if explicit is None:
        raw = os.getenv("OPS_AGENT_PROVIDER", "").strip().lower()
    else:
        raw = explicit.strip().lower()
    if raw == "bedrock":
        raise SystemExit(
            "Bedrock is not enabled in this lab. No AWS resources are created. "
            "Use scripted or ollama."
        )
    if raw in {"scripted", "ollama"}:
        return raw, ""
    if raw:
        raise SystemExit(
            "OPS_AGENT_PROVIDER must be 'ollama' or 'scripted'. "
            "Hosted providers are out of scope for this lab."
        )
    if ollama_reachable():
        return "ollama", "Ollama answered on localhost, so this run uses it."
    return (
        "scripted",
        "Ollama is not reachable on localhost, so this run uses the scripted stand-in.",
    )


# The loop: call the model, run every tool call it returned, append each
# result as a tool message, then call the model again with that history.
def run_loop(question: str, chat, max_steps: int) -> str | None:
    messages: list[dict] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]
    for step in range(1, max_steps + 1):
        print(f"--- step {step} model ---")
        message = chat(messages, TOOL_SCHEMAS)
        calls = _tool_calls(message)
        content = message.get("content") or ""
        if not isinstance(content, str):
            content = str(content)
        # The assistant message goes back into the history as the model wrote it.
        stored: dict = {"role": "assistant", "content": content}
        if message.get("tool_calls"):
            stored["tool_calls"] = message["tool_calls"]
        if message.get("thinking"):
            stored["thinking"] = message["thinking"]
        messages.append(stored)
        # Stop condition: no tool call means this text is the final answer.
        # Prose in the same message as a tool call is not the stop signal.
        if not calls:
            print(f"final: {content}")
            return content
        # Every call in this turn runs before the model is asked again.
        for name, arguments in calls:
            shown = arguments if arguments is not None else {}
            print(f"tool_call: {name} {json.dumps(shown, sort_keys=True)}")
            if arguments is None:
                result = "refused: arguments must be a JSON object"
            else:
                result = dispatch(name, arguments)
            print(f"tool_result: {name} -> {result}")
            # Observation. Ollama matches it to the call with tool_name.
            messages.append({"role": "tool", "tool_name": name, "content": result})
    # The other stop: a model that always requests another tool would
    # otherwise run until the context window filled. create_agent stops
    # the same way when the graph hits its recursion limit.
    print(f"stopped: reached max steps ({max_steps}) before a final answer")
    return None


DEFAULT_QUESTION = (
    "What time is it in UTC? Also count the words in 'the deploy is green'."
)


def _max_steps(explicit: int | None) -> int:
    if explicit is not None:
        return explicit
    raw = os.getenv("HARNESS_MAX_STEPS", "6")
    try:
        return int(raw)
    except ValueError:
        return -1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the from-scratch agent harness.")
    parser.add_argument("--provider", choices=["scripted", "ollama"])
    parser.add_argument("--question", default=None)
    parser.add_argument("--max-steps", type=int, default=None)
    args = parser.parse_args(argv)
    provider, note = resolve_provider(args.provider)
    question = args.question or os.getenv("OPS_AGENT_QUESTION") or DEFAULT_QUESTION
    max_steps = _max_steps(args.max_steps)
    if max_steps < 1:
        print("max steps must be at least 1")
        return 2
    print(f"provider: {provider}")
    if note:
        print(f"note: {note}")
    print(f"question: {question}")
    chat = scripted_chat if provider == "scripted" else ollama_chat
    answer = run_loop(question, chat, max_steps)
    if answer is None:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
