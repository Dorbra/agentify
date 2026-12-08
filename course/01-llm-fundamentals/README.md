# 01 — LLM fundamentals for engineers

**Time:** 2 to 3 hours.
**You finish with:** a concrete picture of tokens, sampling, structured output, and a tool call as JSON your code executes.

## Why this matters

You already debug systems that fail in layers: a client sends a request, a service does the work, a log line tells you which one misbehaved. An LLM call is another request. The surprising part is that the response can be a decision ("call this function") rather than an answer. If you treat the model as a magic string, you cannot operate it. If you treat it as an API with a context limit, a temperature, and a JSON result, you can.

This module is the difference between wrapping a chatbot and running a dependency.

## What you'll learn

- What a token is, and why the context window is a hard budget.
- Temperature and why tool calls in this lab use 0.
- Structured output: a schema instead of prose.
- Tool calling: the model returns JSON, your process runs it.

## Prerequisites

- [Module 00](../00-setup-and-safety/README.md), including `uv sync` inside `ops-agent/`.
- No model download yet. The labs here are deterministic. A live Ollama call is optional at the end.

## The idea

A chat model reads a list of messages and writes the next message. Messages are tokenized. The window is the maximum number of tokens in that list plus the reply. You do not get to keep typing after it fills up. You choose what is in it. That choice is most of LLMOps, and module 04 is where it becomes a design problem. Anthropic's note on [context engineering](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) is the essay version of this paragraph.

```mermaid
flowchart LR
  messages[Messages you send] --> tokenize[Tokenizer]
  tokenize --> window[Context window]
  window --> sample[Next-token sampling]
  sample --> reply[Assistant message]
  reply --> json{Tool call JSON?}
  json -->|yes| yourcode[Your process runs the tool]
  json -->|no| user[Answer to the user]
  yourcode --> messages
```

### Tokens

A token is a chunk of text from the model's vocabulary, not a word. English is often near 4 characters per token. That ratio is a rough estimate for capacity planning. The real count comes from the model's tokenizer, which you do not have to vendor for this course. `lab/approx_tokens.py` prints the estimate and labels it as an estimate.

The practical consequence is the same one you already know from payload limits: a 2MB kubectl log will not fit, and it should not be pasted into the prompt even if it did. Cap tool output. This repo caps it in `guardrails.cap_text`.

### Sampling

Temperature scales how peaked the next-token distribution is. `0` is the stable setting when you want the same tool call for the same question. Higher values are for prose you are willing to see vary. This project sets `OLLAMA_TEMPERATURE=0`.

Qwen3 can also spend tokens "thinking" before the answer. `ChatOllama` exposes that as `reasoning`. This repo sets `reasoning=False` so a tool call is the message, not a paragraph of scratchpad followed by a tool call. You can turn it on later and compare traces. The parameter is documented on `ChatOllama` in `langchain-ollama` 1.2.

### Structured output

Sometimes you want a value, not a paragraph: a repo slug, a boolean, a list of image tags. Pydantic is the schema. `ChatOllama.with_structured_output(...)` asks the model to fill it. When you have no model yet, the schema is still the contract. The lab prints the JSON schema so you can read it the way you read an OpenAPI model.

### Tool calling

A tool call is not the model shelling out. The response contains a name and an arguments object. Your code dispatches it. If the name is not one you registered, you refuse. This is an allowlist, the same shape as a CI job that may call `terraform plan` and may not call `terraform destroy`.

```mermaid
sequenceDiagram
  participant Model
  participant Proc as Your process
  participant API as GitHub API
  Model->>Proc: tool_call latest_ci_runs repo=owner/name
  Proc->>API: GET /repos/owner/name/actions/runs
  API-->>Proc: JSON runs
  Proc->>Model: tool message with that JSON
  Model->>Proc: final answer
```

The dispatcher in `lab/tool_dispatch.py` is that middle box, with the model removed so you can see it.

## Hands-on

From `ops-agent/`, with the venv:

```bash
uv run python ../course/01-llm-fundamentals/lab/approx_tokens.py
uv run python ../course/01-llm-fundamentals/lab/tool_dispatch.py
uv run python ../course/01-llm-fundamentals/lab/schema_demo.py
```

Read `ops-agent/src/ops_agent/tools/ci.py` next to the dispatcher. The checks worth copying into every later tool:

- The repo argument must match `owner/name`.
- `limit` is capped.
- Errors return a string the model can read. They do not raise into the user as a traceback unless the bug is yours.
- The HTTP call has a timeout and a User-Agent.

### Optional: one live call

After `ollama pull qwen3:8b` and the Ollama app is running:

```bash
uv run python ../course/01-llm-fundamentals/lab/live_sample.py
```

If Ollama is down, that script exits 0 and says it skipped. Do not block the rest of the course on it.

## Verify it works

`approx_tokens.py` prints an estimate and the word "estimate". A short sentence is a handful of tokens. The long repeated line is larger. The exact integers depend on the text in the file. What you check is that the long line is larger, and that the script calls the number an estimate.

`tool_dispatch.py` prints the tool call, then a JSON list. With no `GITHUB_TOKEN` and a network path to GitHub, the list contains `workflow`, `branch`, `status`, `conclusion`, and `url` for `langchain-ai/langgraph`. If GitHub is unreachable, the script prints `GitHub API unreachable` or `GitHub API error ...` and still exits 0. A refusal string for a bad repo looks like:

```text
refused: repo must look like 'owner/name' (public repository, one slash)
```

`schema_demo.py` prints a JSON schema with the properties `repo`, `failing`, and `summary`.

The unit tests that lock this behavior:

```bash
uv run pytest tests/test_ci_tool.py -q
```

## Pitfalls

- Counting words and calling them tokens. You will under-budget the window, especially on JSON and logs.
- Temperature 0.7 while you are trying to see whether a tool was called. You will think the agent is flaky when you are sampling.
- Parsing the assistant's prose to decide which function ran. Read `tool_calls` on the message. Prose is not an API.
- Letting a tool return 100KB. Cap it. The next module's agent loop will otherwise spend the whole window on one log.
- Trusting a model to refuse a bad argument. The refusal belongs in the tool, which is code you review.

## Check yourself

1. Who executes a tool call, the model or your process?
2. Why does this lab set temperature to 0 for agents?
3. What does `reasoning=False` change for Qwen3?
4. Why is "about 4 characters per token" not good enough for a quota?

<details>
<summary>Answers</summary>

1. Your process. The model returns the name and the arguments.
2. Tool choice should be stable for the same input. Sampling makes that look like a bug.
3. It turns off Qwen3's thinking mode so the reply is the answer or the tool call, and scratchpad tokens are not mixed into the content.
4. It is a rough English estimate. The real tokenizer and the real text (JSON, stack traces, non-English) decide the bill and whether the call fits the window.

</details>

## Further reading

- [Building effective agents](https://www.anthropic.com/research/building-effective-agents) (Anthropic)
- [Effective context engineering for AI agents](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) (Anthropic)
- [Agentic AI](https://www.deeplearning.ai/courses/agentic-ai/) (DeepLearning.AI, Andrew Ng)
- [Introduction to LangChain, Python](https://academy.langchain.com/courses/foundation-introduction-to-langchain-python) (LangChain Academy)
- [ChatOllama](https://docs.langchain.com/oss/python/integrations/chat/ollama)
- [Structured output](https://docs.langchain.com/oss/python/langchain/structured-output)
- [Tools](https://docs.langchain.com/oss/python/langchain/tools)

## What comes next

[Module 01b](../01b-harness-from-scratch/README.md) writes the loop around this dispatch: a system prompt, three local tools, and a stop, with no framework. [Module 02](../02-first-agent/README.md) then hands that same loop to `create_agent`. You already know what the model is asking for when it does.
