"""The from-scratch harness runs in scripted mode with no socket and no key."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "course" / "01b-harness-from-scratch" / "lab" / "run_harness.py"


def load_harness():
    spec = importlib.util.spec_from_file_location("course_run_harness", LAB)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def harness():
    return load_harness()


@pytest.fixture(autouse=True)
def _isolated_provider_env(monkeypatch):
    """CI sets OPS_AGENT_PROVIDER=scripted for the whole suite. Keep these tests explicit."""
    for name in (
        "OPS_AGENT_PROVIDER",
        "OPS_AGENT_QUESTION",
        "HARNESS_MAX_STEPS",
        "OLLAMA_BASE_URL",
        "OLLAMA_MODEL",
        "OLLAMA_TEMPERATURE",
        "OLLAMA_TIMEOUT",
    ):
        monkeypatch.delenv(name, raising=False)


def test_scripted_default_question_uses_both_tools_then_stops(harness, capsys):
    answer = harness.run_loop(harness.DEFAULT_QUESTION, harness.scripted_chat, max_steps=6)
    out = capsys.readouterr().out
    assert "tool_call: current_time {}" in out
    assert 'tool_call: word_count {"text": "the deploy is green"}' in out
    assert "tool_result: word_count -> 4" in out
    assert "final:" in out
    assert "stopped:" not in out
    assert answer is not None
    assert answer.endswith("The phrase has 4 words.")
    stamp = out.split("tool_result: current_time -> ", 1)[1].splitlines()[0]
    assert stamp in answer


def test_scripted_greeting_does_not_call_a_tool(harness, capsys):
    answer = harness.run_loop("who are you?", harness.scripted_chat, max_steps=6)
    out = capsys.readouterr().out
    assert answer is not None
    assert "lab assistant" in answer
    assert "tool_call:" not in out
    assert "final:" in out


def test_scripted_greeting_ignores_the_system_prompt(harness):
    harness.SYSTEM_PROMPT = "You are a pirate captain."
    message = harness.scripted_chat(
        [
            {"role": "system", "content": "You are a pirate captain."},
            {"role": "user", "content": "who are you?"},
        ],
        harness.TOOL_SCHEMAS,
    )
    assert "tool_calls" not in message
    assert "pirate" not in message["content"].lower()
    assert "lab assistant" in message["content"]


def test_dispatch_is_an_allowlist(harness):
    assert harness.dispatch("word_count", {"text": "the deploy is green"}) == "4"
    assert harness.dispatch("word_count", {}).startswith("refused:")
    assert harness.dispatch("kubectl_delete", {}).startswith("refused: unknown tool")
    assert harness.dispatch("read_local_note", {"note_id": "../etc/passwd"}).startswith(
        "refused:"
    )
    note = harness.dispatch("read_local_note", {"note_id": "disk-pressure"})
    assert "disk pressure" in note
    assert "refused:" not in note


def test_tool_result_is_appended_after_the_assistant_call(harness, capsys):
    seen = {}

    def chat(messages, tools):
        if any(message.get("role") == "tool" for message in messages):
            seen["history"] = messages
            return {"role": "assistant", "content": "done"}
        return {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {
                    "id": "call_1",
                    "function": {"name": "current_time", "arguments": {}},
                }
            ],
        }

    answer = harness.run_loop("what time is it?", chat, max_steps=4)
    assert answer == "done"
    history = seen["history"]
    assistant = next(message for message in history if message.get("role") == "assistant")
    tool = next(message for message in history if message.get("role") == "tool")
    assert history.index(assistant) < history.index(tool)
    assert assistant["tool_calls"][0]["id"] == "call_1"
    assert tool["tool_name"] == "current_time"
    assert "final: done" in capsys.readouterr().out


def test_string_arguments_are_parsed_before_dispatch(harness, capsys):
    def chat(messages, tools):
        if any(message.get("role") == "tool" for message in messages):
            return {"role": "assistant", "content": "done"}
        return {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {
                    "function": {
                        "name": "word_count",
                        "arguments": '{"text": "the deploy is green"}',
                    }
                }
            ],
        }

    answer = harness.run_loop("count", chat, max_steps=4)
    out = capsys.readouterr().out
    assert answer == "done"
    assert "tool_result: word_count -> 4" in out


def test_max_steps_guard_stops_a_model_that_never_answers(harness, capsys):
    calls = {"n": 0}

    def always(messages, tools):
        calls["n"] += 1
        return {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {"function": {"name": "current_time", "arguments": {}}}
            ],
        }

    answer = harness.run_loop("loop", always, max_steps=3)
    out = capsys.readouterr().out
    assert answer is None
    assert calls["n"] == 3
    assert out.count("tool_call: current_time") == 3
    assert "stopped: reached max steps (3) before a final answer" in out


def test_main_scripted_does_not_open_a_socket(harness, monkeypatch, capsys):
    def boom(*_args, **_kwargs):
        raise AssertionError("scripted mode opened a socket")

    monkeypatch.setattr(harness.urllib.request, "urlopen", boom)
    monkeypatch.delenv("OPS_AGENT_PROVIDER", raising=False)
    code = harness.main(["--provider", "scripted"])
    out = capsys.readouterr().out
    assert code == 0
    assert "provider: scripted" in out
    assert "final:" in out
    assert "The phrase has 4 words." in out


def test_env_scripted_does_not_probe_ollama(harness, monkeypatch, capsys):
    monkeypatch.setenv("OPS_AGENT_PROVIDER", "scripted")

    def boom():
        raise AssertionError("scripted mode probed Ollama")

    monkeypatch.setattr(harness, "ollama_reachable", boom)
    assert harness.main([]) == 0
    assert "provider: scripted" in capsys.readouterr().out


def test_auto_falls_back_when_ollama_is_down(harness, monkeypatch, capsys):
    monkeypatch.delenv("OPS_AGENT_PROVIDER", raising=False)
    monkeypatch.setattr(harness, "ollama_reachable", lambda: False)
    code = harness.main([])
    out = capsys.readouterr().out
    assert code == 0
    assert "provider: scripted" in out
    assert "not reachable" in out
    assert "final:" in out


def test_auto_uses_ollama_when_the_probe_succeeds(harness, monkeypatch, capsys):
    monkeypatch.delenv("OPS_AGENT_PROVIDER", raising=False)
    monkeypatch.setattr(harness, "ollama_reachable", lambda: True)

    def chat(messages, tools):
        return {"role": "assistant", "content": "from-ollama"}

    monkeypatch.setattr(harness, "ollama_chat", chat)
    code = harness.main(["--question", "hi"])
    out = capsys.readouterr().out
    assert code == 0
    assert "provider: ollama" in out
    assert "final: from-ollama" in out


def test_explicit_ollama_does_not_silently_fall_back(harness, monkeypatch):
    def down(messages, tools):
        raise SystemExit("Ollama chat failed at http://127.0.0.1:11434: down")

    monkeypatch.setattr(harness, "ollama_chat", down)
    with pytest.raises(SystemExit, match="Ollama chat failed"):
        harness.main(["--provider", "ollama", "--question", "hi"])


def test_bedrock_and_hosted_names_are_refused(harness):
    with pytest.raises(SystemExit, match="No AWS resources are created"):
        harness.resolve_provider("bedrock")
    with pytest.raises(SystemExit, match="ollama"):
        harness.resolve_provider("openai")


def test_remote_ollama_url_is_refused_before_a_request(harness, monkeypatch):
    monkeypatch.setenv("OLLAMA_BASE_URL", "https://example.com")

    def boom(*_args, **_kwargs):
        raise AssertionError("refused URL was still requested")

    monkeypatch.setattr(harness.urllib.request, "urlopen", boom)
    with pytest.raises(SystemExit, match="localhost"):
        harness.ollama_chat([], [])
    assert harness.ollama_reachable() is False


def test_ollama_chat_posts_tools_and_disables_thinking(harness, monkeypatch):
    captured = {}

    class FakeResponse:
        def read(self):
            return json.dumps(
                {"message": {"role": "assistant", "content": "pong"}}
            ).encode()

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

    def fake_urlopen(request, timeout=0):
        captured["url"] = request.full_url
        captured["body"] = json.loads(request.data.decode())
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    monkeypatch.setattr(harness.urllib.request, "urlopen", fake_urlopen)
    message = harness.ollama_chat(
        [{"role": "user", "content": "hi"}],
        harness.TOOL_SCHEMAS,
    )
    assert message["content"] == "pong"
    assert captured["url"].endswith("/api/chat")
    assert captured["body"]["stream"] is False
    assert captured["body"]["think"] is False
    assert captured["body"]["model"] == "qwen3:8b"
    assert captured["body"]["options"]["temperature"] == 0.0
    assert captured["body"]["tools"] == harness.TOOL_SCHEMAS
    assert captured["timeout"] == 120.0


def test_cli_scripted_mode_exits_zero_with_no_daemon():
    env = os.environ.copy()
    env["OPS_AGENT_PROVIDER"] = "scripted"
    env["OLLAMA_BASE_URL"] = "http://127.0.0.1:9"
    env.pop("OPS_AGENT_QUESTION", None)
    env.pop("HARNESS_MAX_STEPS", None)
    result = subprocess.run(
        [sys.executable, str(LAB)],
        cwd=ROOT / "ops-agent",
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "provider: scripted" in result.stdout
    assert "tool_call: current_time" in result.stdout
    assert "tool_call: word_count" in result.stdout
    assert "The phrase has 4 words." in result.stdout
    assert "Ollama chat failed" not in result.stdout + result.stderr


def test_cli_max_steps_exits_nonzero():
    env = os.environ.copy()
    env["OPS_AGENT_PROVIDER"] = "scripted"
    env["OLLAMA_BASE_URL"] = "http://127.0.0.1:9"
    result = subprocess.run(
        [sys.executable, str(LAB), "--provider", "scripted", "--max-steps", "1"],
        cwd=ROOT / "ops-agent",
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1, result.stdout + result.stderr
    assert "stopped: reached max steps (1) before a final answer" in result.stdout
    assert "tool_call: word_count" not in result.stdout


def test_schemas_match_the_three_functions(harness):
    names = [item["function"]["name"] for item in harness.TOOL_SCHEMAS]
    assert names == ["current_time", "word_count", "read_local_note"]
    assert set(names) == set(harness.TOOL_FUNCTIONS)
    for item in harness.TOOL_SCHEMAS:
        assert item["type"] == "function"
        assert item["function"]["parameters"]["type"] == "object"
    assert "lab assistant" in harness.SYSTEM_PROMPT
    assert "goal" in harness.SYSTEM_PROMPT.lower()


def test_course_map_lists_the_harness_before_module_02():
    root = (ROOT / "README.md").read_text(encoding="utf-8")
    course = (ROOT / "course" / "README.md").read_text(encoding="utf-8")
    for text in (root, course):
        assert "01b-harness-from-scratch" in text
        assert text.index("01b-harness-from-scratch") < text.index("02-first-agent")
    glossary = (ROOT / "docs" / "glossary.md").read_text(encoding="utf-8")
    assert "| Harness |" in glossary
