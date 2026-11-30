# 06 — Observability

**Time:** about 2 hours.
**You finish with:** the tracing half of capstone milestone M6. A local Phoenix UI and a switch that exports spans only when you turn it on.

## Why this matters

You would not run a service with no request log and no trace id. An agent fails in the same boring ways: the model was slow, the tool returned the wrong shape, retrieval ranked the wrong page, the loop ran eight times. None of that is visible in the final sentence. Spans are how you see it. The vocabulary is the one you already use with X-Ray or any OpenTelemetry backend: a trace for the request, a span per hop, attributes for the interesting fields.

Phoenix is the local backend. LangSmith is the hosted one. CloudWatch and AgentCore Observability are the AWS names for the same idea. You learn the spans here, on localhost, where a runbook cannot leave the machine.

## What you'll learn

- What to look at in a trace: model span, tool span, latency, token counts when the exporter has them.
- How this repo wires Phoenix: `register(..., auto_instrument=True)` plus `openinference-instrumentation-langchain`.
- When LangSmith is reasonable, and the billing switch you should not flip.

## Prerequisites

- [Module 05](../05-tools-and-mcp/README.md).
- A container engine for Phoenix. Docker Desktop or Colima, from module 00.
- The tracing extra, already in `uv sync --extra tracing`.

## The idea

```mermaid
flowchart LR
  agent[Agent process] -->|OTLP| phoenix[Phoenix on 127.0.0.1:6006]
  agent --> ollama[Ollama on 127.0.0.1:11434]
  phoenix --> you[You, in a browser]
```

`ops_agent/tracing.py` calls `phoenix.otel.register(project_name="ops-agent", auto_instrument=True)`. `auto_instrument=True` turns on every OpenInference instrumentor that is installed. This project installs `openinference-instrumentation-langchain`, so LangChain and LangGraph calls become spans. The register function reads `PHOENIX_COLLECTOR_ENDPOINT`. `.env.example` sets it to `http://127.0.0.1:6006`. If the variable is unset, the library's default is that same local URL. Nothing in this path requires an account.

The agent does not call `setup_tracing()` unless `OPS_AGENT_TRACING` is `1`, `true`, or `phoenix`. Leave it empty and the process does not open an exporter. That default is deliberate. Observability that phones home is not observability, it is a second data path.

Phoenix also ships an eval UI. Module 07 stays on pytest, which you already know how to run in CI. Use Phoenix's eval screens later if you want a place to click through a dataset. The score that gates a change should still be a test.

### What you look at

Open one trace and answer, in order:

1. Which tools ran, and with what arguments? This is the trajectory, and it is the first thing that tells you the model mis-routed.
2. How long was the model span versus the tool span? A slow GitHub call is not a slow model. You already split those in APM.
3. Did retrieval return the source you expected? The tool span's output includes the filename.
4. How many model calls were there? A loop that re-calls the same tool is a prompt or schema bug, not a reason to raise temperature.
5. Token counts, when the span has them. They are the bill, even when the bill is electricity on your laptop.

### LangSmith, optional

The Developer plan is $0 and includes 5,000 base traces a month, one seat. Base traces on LangSmith Cloud are retained 14 days. If you add a payment method, the 5,000-trace monthly cap comes off and further traces are billed. Do not add a card for this course. Do not send work code, logs, or runbooks. The switch, if you use it on public data only, is `LANGSMITH_TRACING=true` plus `LANGSMITH_API_KEY` and `LANGSMITH_PROJECT`. Those lines are comments in `.env.example`.

Studio from module 03 is the same account. Same rule.

Langfuse self-hosted is another local option, via their [Docker Compose guide](https://langfuse.com/self-hosting/deployment/docker-compose). This repo's compose file runs Phoenix only, so you have one UI to learn. You can add Langfuse later. You do not need both to understand spans.

## Hands-on

```bash
cd ~/agent-lab/ops-agent
source ./lab.env
docker compose up -d
uv run python ../course/06-observability/lab/tracing_check.py
```

Open `http://127.0.0.1:6006`. Then, with Ollama up if you want a real model span, or with the scripted provider if you only want to see that the exporter does not crash:

```bash
OPS_AGENT_TRACING=phoenix OPS_AGENT_PROVIDER=scripted \
OPS_AGENT_QUESTION="Hi, who are you?" \
uv run python -m ops_agent.agent
```

Refresh Phoenix. You should see a project named `ops-agent`. The scripted model still goes through LangChain, so the chain span exists. A live model adds a chat span with the model name.

Shut it down when you are done: `docker compose down`. The cleanup script prints the `docker rm` command as well.

## Verify it works

`tracing_check.py` prints:

```text
phoenix.otel.register is importable
tracing stays off until OPS_AGENT_TRACING=phoenix
```

It does not start an exporter. Starting one is the compose step.

```bash
uv run pytest tests/test_safety_and_versions.py::test_tracing_symbol_imports -q
```

If Docker is not available, you can still pass the test. You cannot see the UI. Say so in your notes and continue to module 07. The evals do not need Phoenix.

## Pitfalls

- Publishing Phoenix on `0.0.0.0`. The compose file binds `127.0.0.1:6006` and `127.0.0.1:4317`. Keep it that way on a work laptop.
- Turning on LangSmith tracing globally in your shell profile. A later experiment will ship work data without you noticing. Set it in `.env` for one project, or not at all.
- Adding a credit card "so the trace cap does not annoy me." That converts the free tier into a bill.
- Debugging from the final answer. The final answer hides a wrong tool argument that the span shows.
- Expecting token usage on every provider. `ChatOllama`'s integration table in the LangChain docs has historically left token usage empty even when tool calling works. If the span has no token count, time the span. Do not invent a count.

## Check yourself

1. What is the difference between a trace and a span?
2. Why is tracing off unless `OPS_AGENT_TRACING` is set?
3. What happens to the Developer plan if you add a payment method?
4. Which span do you open first when the answer is wrong?

<details>
<summary>Answers</summary>

1. A trace is the whole run. A span is one step: model, tool, retrieval.
2. Because an exporter is a data path. The default should keep prompts on the machine until you ask to record them.
3. The hard 5,000-trace monthly cap for accounts with no card is removed, and traces past the included amount are billed. Do not add a card for this lab.
4. The tool spans. Confirm the route and the arguments before you blame the prose.

</details>

## Further reading

- [Phoenix docs](https://arize.com/docs/phoenix)
- [LangChain tracing with Phoenix](https://arize.com/docs/phoenix/integrations/python/langchain/langchain-tracing)
- [Phoenix OpenTelemetry setup](https://arize.com/docs/phoenix/tracing/how-to-tracing/setup-tracing/setup-using-phoenix-otel)
- [LangSmith pricing](https://www.langchain.com/pricing)
- [Introduction to LangSmith](https://academy.langchain.com/courses/intro-to-langsmith)
- [Langfuse with Docker Compose](https://langfuse.com/self-hosting/deployment/docker-compose)

## What comes next

A trace tells you about one run. [Module 07](../07-evals/README.md) turns a list of questions into a test that fails when the route regresses. That is the part you can put on a pull request.
