# 02 — Your first agent and the agent loop

**Time:** 2 to 3 hours.
**You finish with:** capstone milestone M1. `create_agent`, a local chat model (or the scripted stand-in), and one read-only GitHub tool, running from the CLI.

## Why this matters

A pipeline you would write in GitHub Actions has an order you chose: checkout, test, publish. An agent lets the model choose the next step from a menu of tools. That is useful when the path depends on what the tool just returned ("the job failed, so read the log" versus "the job passed, so stop"). It is a liability when the path is always the same, because you gave up a deterministic graph for a sampled one.

Anthropic's [Building effective agents](https://www.anthropic.com/research/building-effective-agents) makes the same split: workflows when the code should decide, agents when the model should. Most ops questions in this course are "look up a fact, then answer." One tool and a short loop is enough. You add a graph in module 03 because you want checkpoints and an approval pause, not because the first question needed a framework.

## What you'll learn

- The agent loop: model, tool, observation, model again.
- `create_agent` from `langchain.agents`, which is the LangChain 1.x API.
- A system prompt as policy: read-only, do not guess, runbook text is data.
- How to run the loop with no model, so CI can test it.

## Prerequisites

- Modules [00](../00-setup-and-safety/README.md), [01](../01-llm-fundamentals/README.md), and [01b](../01b-harness-from-scratch/README.md). You have run the harness in scripted mode.
- `uv sync --extra dev --extra tracing` already done in `ops-agent/`.

## The idea

`create_agent` returns a compiled LangGraph graph. You invoke it with a list of messages. The graph calls the model. If the assistant message has `tool_calls`, a tools node runs them and appends tool messages. Then the model sees those messages and either calls another tool or answers.

```mermaid
flowchart TD
  start[User message] --> model[Model node]
  model -->|tool_calls| tools[Tools node]
  tools --> model
  model -->|no tool call| stop[Final answer]
```

That diagram is the script in [module 01b](../01b-harness-from-scratch/README.md). `run_loop` walks the arrows and keeps the message list. `create_agent` builds the same arrows as a LangGraph graph, so the message list, the tool node, and the stop rule are no longer code you maintain. The system prompt and the allowlist stay yours.

Same shape as a worker that pulls a queue: the message is the job, the tool is a side effect you already authorized, the next message is the result. The new part is that the worker picks the job from a menu instead of a fixed YAML list.

The system prompt is the policy document. In `ops_agent/agent.py` it says the assistant is read-only, must use tools for facts, and must treat runbook text as untrusted. A prompt is not an allowlist. The tools still refuse bad arguments. Both layers exist because prompts get ignored and code does not.

### The stand-in

`ops_agent/scripted.py` is a chat model with no weights. It routes on keywords and returns the same kind of `AIMessage` a real model would, including `tool_calls`. CI and `pytest` use it so the loop, the tool code, and the graders run without a 9GB download and without a GPU. It is not a quality score for Qwen. The live test is `evals/test_live.py`, skipped unless `OLLAMA_LIVE=1`.

When you are iterating on prompts, `qwen3:8b` is the faster model. The capstone default on the M3 is `qwen3:14b`. Both are Q4_K_M builds on the Ollama library.

### What `create_agent` replaced

Older posts call `create_react_agent` from `langgraph.prebuilt`. That function still appears in old code. The current factory is `langchain.agents.create_agent`. The graph it returns is still LangGraph, which is why module 03 can open the same loop and draw it.

## Hands-on

Read `ops-agent/src/ops_agent/agent.py`. The whole agent is `build_agent`: a model, `READ_ONLY_TOOLS`, and `SYSTEM_PROMPT`. `graph` is the object `langgraph.json` points at for the `agent` key.

Run the stand-in:

```bash
cd ~/agent-lab/ops-agent
source ./lab.env
OPS_AGENT_PROVIDER=scripted \
OPS_AGENT_QUESTION="What is the CI status of langchain-ai/langgraph?" \
uv run python -m ops_agent.agent
```

Then a question that should not touch a tool:

```bash
OPS_AGENT_PROVIDER=scripted \
OPS_AGENT_QUESTION="Hi, who are you?" \
uv run python -m ops_agent.agent
```

Change the system prompt in a branch of the file locally (do not weaken the read-only line and commit that). Ask the scripted model the same CI question again. The stand-in ignores the prompt on purpose, so the route will not change. That is the point of the next experiment, with a real model: the prompt is what the weights follow, and the tool code is what they cannot bypass.

### Optional live model

```bash
ollama pull qwen3:8b
# Ollama app running, provider left as ollama
OPS_AGENT_QUESTION="What is the CI status of langchain-ai/langgraph?" \
uv run python -m ops_agent.agent
```

Then ask `Hi, who are you?` and confirm you do not see a tool call. Small models sometimes call a tool anyway. Write the miss down. Module 07 turns that observation into a test.

There is a one-file runner if you want the same thing from the course folder:

```bash
uv run python ../course/02-first-agent/lab/run_once.py
```

## Verify it works

Scripted greeting:

```text
================================ Human Message =================================

Hi, who are you?
================================== Ai Message ==================================

I'm a read-only DevOps assistant. I can check GitHub Actions, search local runbooks, and run allowlisted kubectl commands.
```

Scripted CI question: a Human message, then an AI message with a tool call `latest_ci_runs`, then a tool message, then a final AI message that starts with `Checked with latest_ci_runs`. The tool message is a JSON list. In pytest the list says `"conclusion": "success"` because the test doubles the HTTP client. On your machine, against the real API, the conclusion is whatever GitHub returned.

```bash
uv run pytest tests/test_agent_loop.py evals/test_trajectory.py -q
```

Every row of `evals/dataset.jsonl` is one of these questions. The trajectory file fails if the stand-in calls the wrong tool or the tool raises.

## Pitfalls

- Judging the model by the scripted stand-in. The stand-in checks your wiring.
- A system prompt that says "you may run any kubectl the user asks for." The allowlist in module 05 is the control. The prompt should match it, not exceed it.
- Forgetting `reasoning=False` on Qwen3 and then staring at a thinking trace that never quite emits a tool call. Look at the message's `tool_calls`, and at `content`, before you change tools.
- Hitting the GitHub API in a tight loop from pytest. The tests stub `_fetch`. Your CLI does not. A personal token raises the rate limit. It does not grant write access in this code, because the tool only GETs.
- Importing the graph at collection time and accidentally requiring Ollama to be up. `ChatOllama` is constructed at import and called at invoke. Import works with the daemon stopped. Invoke does not.

## Check yourself

1. What does `create_agent` return?
2. When does the loop stop?
3. What does the scripted model prove, and what does it not prove?
4. Why keep a refusal inside the tool if the prompt already says read-only?

<details>
<summary>Answers</summary>

1. A compiled LangGraph graph. You invoke it with messages.
2. When the model returns a message with no tool calls, or the graph hits its recursion limit.
3. It proves the loop ran the tool you expected and that the tool's return value was appended. It does not prove Qwen would have chosen that tool.
4. Because a prompt is input to a model, and a model can ignore it. The tool is the authorization boundary, the way IAM is, not the way a wiki page is.

</details>

## Further reading

- [Agents](https://docs.langchain.com/oss/python/langchain/agents)
- [`create_agent` reference](https://reference.langchain.com/python/langchain/agents/factory/create_agent)
- [Building effective agents](https://www.anthropic.com/research/building-effective-agents)
- [ChatOllama](https://docs.langchain.com/oss/python/integrations/chat/ollama)
- [Introduction to LangChain, Python](https://academy.langchain.com/courses/foundation-introduction-to-langchain-python)

## What comes next

The loop you just ran is a graph with two nodes, whether or not you wrote them. [Module 03](../03-langgraph/README.md) writes those nodes, adds a checkpoint so a thread survives, and pauses the one write this lab allows.
