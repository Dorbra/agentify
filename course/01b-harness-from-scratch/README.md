# 01b — A harness from scratch

**Time:** 1.5 to 2 hours.
**You finish with:** a small agent you can read in one file. A system prompt, three local tools, and a loop you wrote, running with no framework and no API key.

## Why this matters

Module 01 showed that a tool call is JSON your process executes. The next step is the thing people call an agent: the model may ask for a tool, your code runs it, and you call the model again with the result. The code that owns that cycle is the harness. LangChain's `create_agent` is a harness. So is a 200-line script. If you have only ever called the factory, the loop is a black box. This module opens the box before module 02 closes it again on purpose.

You already operate this shape. A worker pulls a job, runs an allowlisted command, writes the result back, and stops on a condition you set. The new part is that the model picks the next job from a menu.

## What you'll learn

- What a harness is: prompt, tools, model call, loop, stop.
- A system prompt as identity and goal.
- A tool as a Python function plus a JSON schema.
- The loop, written out: call, dispatch, append, repeat.
- Two stops: a final answer, and a max-steps guard.
- How each of those pieces maps onto `create_agent` in module 02.

## Prerequisites

- [Module 00](../00-setup-and-safety/README.md), including `uv sync` inside `ops-agent/`.
- [Module 01](../01-llm-fundamentals/README.md). You can say who executes a tool call.
- No model download. Scripted mode is the default path for this lab. Ollama is optional at the end.

## The idea

A harness is the program around the model. The model does not loop, and it does not run your functions. The harness does both.

This one is `lab/run_harness.py`. It has five pieces:

1. **Identity.** `SYSTEM_PROMPT` says the assistant is a lab assistant on this laptop, and that its goal is to answer with the tools it was given.
2. **Tools.** `current_time`, `word_count`, and `read_local_note` are ordinary functions. `TOOL_SCHEMAS` is the menu sent to the model: name, description, and a JSON schema for the arguments. `dispatch` is the allowlist. A name that is not in the dict is refused. The note tool reads a dict in the process. It does not touch the filesystem.
3. **The model call.** `scripted_chat` routes on keywords and returns the same shape a real model would: an assistant message, sometimes with `tool_calls`. `ollama_chat` POSTs that conversation to a local Ollama server at `/api/chat`, with `stream: false` and `think: false`. The HTTP client is `urllib`. There is no SDK.
4. **The loop.** `run_loop` sends the message list, and if the reply contains tool calls it runs each one and appends a tool message. Then it calls the model again.
5. **The stop.** An assistant message with no tool calls is the final answer. `HARNESS_MAX_STEPS` (default 6) is the other stop. A model that asks for a tool on every turn would otherwise fill the context window. `create_agent` stops on the same two conditions: no tool call, or the graph's recursion limit.

```mermaid
flowchart TD
  start[User message plus system prompt] --> model[Harness calls the model]
  model -->|tool_calls| dispatch[Harness runs the function]
  dispatch --> observe[Append a tool message]
  observe --> model
  model -->|no tool call| stop[Final answer]
  model -->|step cap| guard[Stop: max steps]
```

The scripted stand-in ignores `SYSTEM_PROMPT` on purpose. It exists so the loop, the dispatch, and the stop can run in CI with no weights and no daemon. Editing the prompt and watching the scripted answer stay put is the demonstration. A real model is what follows the prompt. The tool code is what it cannot bypass. Module 02 makes the same point with `ScriptedChatModel`.

`OPS_AGENT_PROVIDER` matches the rest of the course: `scripted` or `ollama`. Bedrock and any other name are refused, and nothing in this file opens an AWS session. If you leave the variable unset and pass no flag, the script probes `127.0.0.1:11434` and falls back to scripted when Ollama is down. Later modules do not fall back. They use Ollama unless you set `scripted`. This module falls back so the first run works on a machine with no model yet.

## Hands-on

From `ops-agent/`, with the venv:

```bash
cd ~/agent-lab/ops-agent
source ./lab.env
OPS_AGENT_PROVIDER=scripted \
  uv run python ../course/01b-harness-from-scratch/lab/run_harness.py
```

You should see three model steps: `current_time`, then `word_count` for the phrase `the deploy is green`, then a final line that quotes both results. The timestamp is the clock on your machine. The word count is 4.

A question that should not touch a tool:

```bash
OPS_AGENT_PROVIDER=scripted \
  uv run python ../course/01b-harness-from-scratch/lab/run_harness.py \
  --question "who are you?"
```

The flag form is the same thing:

```bash
uv run python ../course/01b-harness-from-scratch/lab/run_harness.py \
  --provider scripted \
  --question "Read the lab note about disk pressure."
```

A missing note is a refusal string, not a traceback:

```bash
uv run python ../course/01b-harness-from-scratch/lab/run_harness.py \
  --provider scripted \
  --question "Read the lab note about something else."
```

### Optional: Ollama

After `ollama pull qwen3:8b` and the Ollama app is running:

```bash
OPS_AGENT_PROVIDER=ollama \
OPS_AGENT_QUESTION="What time is it in UTC?" \
  uv run python ../course/01b-harness-from-scratch/lab/run_harness.py
```

`OLLAMA_MODEL` defaults to `qwen3:8b`, the same name `ops_agent/models.py` uses. `think` is false so the reply is the tool call, not a scratchpad. If you set `OPS_AGENT_PROVIDER=ollama` and the daemon is down, the script exits with an error. It does not quietly switch to scripted. Unset the variable, or pass `--provider scripted`, to force the stand-in.

With both the variable and the flag omitted, a reachable local daemon selects Ollama:

```bash
env -u OPS_AGENT_PROVIDER \
  uv run python ../course/01b-harness-from-scratch/lab/run_harness.py
```

The first lines are `provider:` and, when the choice was automatic, `note:`.

### Try this

Do these on a local edit. You do not need to keep the edits.

1. **Add a tool.** Write `shout(text: str) -> str` that returns `text.upper()`, add a schema next to the others, and add the function to `TOOL_FUNCTIONS`. Teach `scripted_chat` to plan a `shout` call when the question contains the word `shout`. Run `--provider scripted --question "Shout 'deploy is green'."`. You should see the tool result `DEPLOY IS GREEN` and a final answer that includes it. That is the whole distance between "a function" and "a tool the agent can choose."
2. **Break the stop.** In `scripted_chat`, make the function always `return _assistant("", "current_time", {})` before it can build a final answer. Run `--provider scripted --max-steps 3`. You get three `tool_call: current_time` lines and then `stopped: reached max steps (3) before a final answer`, and the process exits 1. Put the final-answer path back. The guard is the difference between a demo and a loop that runs until the window is full.
3. **Watch the prompt miss the stand-in.** Change `SYSTEM_PROMPT` so the assistant claims a different name. Run `--provider scripted --question "who are you?"`. The sentence does not change. The stand-in never reads that constant. With `OPS_AGENT_PROVIDER=ollama` and the same question, the name in the answer follows the prompt you wrote. Then ask for a tool named `shout` before you have added it. `dispatch` returns `refused: unknown tool shout`. The prompt can ask. The allowlist decides.

## How this maps to module 02

[Module 02](../02-first-agent/README.md) runs `create_agent` from `langchain.agents`. The graph it returns is the loop in this file, with the bookkeeping moved into LangGraph.

| This file | `create_agent` in module 02 |
| --- | --- |
| `SYSTEM_PROMPT` | `system_prompt=` in `ops_agent/agent.py` |
| `TOOL_SCHEMAS` plus `TOOL_FUNCTIONS` | The tool objects in `READ_ONLY_TOOLS` |
| `dispatch` | The tools node. Unknown names never run. |
| `run_loop` | Model node, then tools node, then model node again |
| No `tool_calls` on the assistant message | The graph routes to the end |
| `HARNESS_MAX_STEPS` | The graph recursion limit |
| `scripted_chat` | `ScriptedChatModel` in `ops_agent/scripted.py` |
| `ollama_chat` POST `/api/chat` | `ChatOllama` from `ops_agent/models.py` |

You are not expected to keep this script in sync with the capstone. The capstone tools talk to GitHub, runbooks, and kubectl. These three tools stay local so you can change them without a network and without a cluster.

## Verify it works

Scripted default question:

```text
provider: scripted
question: What time is it in UTC? Also count the words in 'the deploy is green'.
--- step 1 model ---
tool_call: current_time {}
tool_result: current_time -> 2026-12-07T16:05:01+00:00
--- step 2 model ---
tool_call: word_count {"text": "the deploy is green"}
tool_result: word_count -> 4
--- step 3 model ---
final: UTC time is 2026-12-07T16:05:01+00:00. The phrase has 4 words.
```

The timestamp will be yours. Check that the final line repeats the tool result, that the word count is 4, and that the process exits 0.

Scripted greeting: one model step, a `final:` line that says it is a lab assistant, and no `tool_call` line.

`who are you?` under `--max-steps 1` still exits 0, because the first reply is already final. The default question under `--max-steps 1` prints the clock tool, then `stopped: reached max steps (1) before a final answer`, and exits 1.

```bash
uv run pytest tests/test_harness_lab.py tests/test_course_labs.py -q
```

Those tests set `OPS_AGENT_PROVIDER=scripted`. They do not open a socket.

## Pitfalls

- Treating the scripted answer as a grade for Qwen. The stand-in checks the wiring. It will call `current_time` whenever the question says "time", including when that is the wrong tool.
- Parsing the assistant's prose to decide which function ran. This loop reads `tool_calls`. A sentence that mentions a tool name is not a call.
- Raising from a tool into the user's terminal. Return a `refused:` string. The model can read it. A traceback ends the loop in a place you did not plan.
- Forgetting the max-steps guard while you experiment with a model that likes to call tools. Set `--max-steps 4` before you point the script at Ollama.
- Pointing `OLLAMA_BASE_URL` at a hosted endpoint. This file refuses anything that is not localhost.
- Leaving `think` on for Qwen3 and then staring at an empty `content` while the scratchpad ate the turn. The request sets `think` to false. The field that matters on the reply is `tool_calls`.

## Check yourself

1. What is the harness, as opposed to the model?
2. Who executes a tool call in this script?
3. What two conditions end `run_loop`?
4. Why does editing `SYSTEM_PROMPT` leave the scripted "who are you?" answer unchanged?
5. Which argument of `create_agent` corresponds to `SYSTEM_PROMPT`, and which stop in this file corresponds to the graph recursion limit?

<details>
<summary>Answers</summary>

1. The harness is your program: the prompt, the tool menu, the loop, and the stop. The model only returns the next message.
2. `dispatch` in this process. The model returns a name and arguments.
3. The assistant message has no tool calls, or the step counter reaches `max_steps`.
4. `scripted_chat` routes on keywords and never reads the system message. The prompt is for a real model. The allowlist is for both.
5. `system_prompt=`. `HARNESS_MAX_STEPS` is the recursion limit.

</details>

## Further reading

- [Building effective agents](https://www.anthropic.com/research/building-effective-agents) (Anthropic)
- [Ollama tool calling](https://docs.ollama.com/capabilities/tool-calling)
- [Ollama chat API](https://docs.ollama.com/api/chat)
- [Agents](https://docs.langchain.com/oss/python/langchain/agents) (what module 02 will wrap around this loop)
- [Introduction to LangChain, Python](https://academy.langchain.com/courses/foundation-introduction-to-langchain-python) (LangChain Academy)

## What comes next

[Module 02](../02-first-agent/README.md) puts this loop inside `create_agent`. You stop maintaining the message list. The prompt, the allowlist, and the two ways the loop stops stay the same.
