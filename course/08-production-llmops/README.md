# 08 — Production and LLMOps

**Time:** 2 to 3 hours.
**You finish with:** capstone milestone M7's shape. A container that does not contain the model, a CI workflow that runs the offline evals, and a security checklist you can defend.

## Why this matters

LLMOps is DevOps for a system whose behavior moves when the prompt, the tool, or the model tag moves. The model weights are usually someone else's. Your job is the rest: the image, the config, the eval gate, the secrets, the blast radius of a tool. That is closer to operating a CI platform than to training a classifier. Classic MLOps (a training run, a registry, an endpoint) still exists. Module 09 puts it next to SageMaker so you can see the boundary. This module is the application you would actually be on call for.

## What you'll learn

- What belongs in the image, and what must stay on the host (the model, on a Mac).
- `langgraph dockerfile` versus the Dockerfile in this repo.
- Prompt and model versioning without a platform.
- Guardrails you can unit test: secret redaction, injection flags, allowlists.
- The threat you actually have locally: prompt injection through a tool result.

## Prerequisites

- [Module 07](../07-evals/README.md).
- A container engine if you want to build the image. The Dockerfile is readable without a build.

## The idea

```mermaid
flowchart TD
  pr[Pull request] --> ci[GitHub Actions]
  ci --> pytest[pytest offline evals]
  pytest -->|green| image[Container build]
  image --> proc[Agent process]
  proc --> model[Ollama on the host]
  proc --> tools[Allowlisted tools]
```

### The image

`ops-agent/Dockerfile` is a `python:3.12-slim` image. It installs the package and the runbooks. It does not download Qwen. `OLLAMA_BASE_URL` defaults to `http://host.docker.internal:11434`, which is how a container on Docker Desktop or Colima reaches the app on the Mac. Building the model into the image would throw away Metal and add gigabytes you do not want in a registry.

`langgraph dockerfile -c langgraph.json Dockerfile.agent-server` writes a different file. The CLI docs show it `FROM langchain/langgraph-api`, which is LangChain's Agent Server image, the production counterpart of `langgraph dev`. Read that generated file before you use it. It is a deployment artifact for Agent Server, not the lab image, and this course does not claim it is free of a LangSmith deployment agreement. The lab image is the slim one. The command to generate the other is in the [CLI reference](https://docs.langchain.com/langsmith/cli).

```bash
docker build -t ops-agent:local .
docker run --rm -e OPS_AGENT_PROVIDER=scripted \
  -e OPS_AGENT_QUESTION="Hi, who are you?" \
  ops-agent:local
```

You will not have kind's kubeconfig inside that container unless you mount it. Do not mount your work kubeconfig. Mount `ops-agent/.kube/agent-lab.yaml` read-only if you must.

### Versioning

You already version this with git. Do it on purpose:

- The model tag is `OLLAMA_MODEL` in `.env`, not a silent `:latest` in code. The default in code is `qwen3:8b`. The capstone tag on the M3 is `qwen3:14b`. Changing the tag is a change you can diff.
- The system prompt lives in `agent.py`, so a prompt edit is a commit and a CI run.
- The dataset is `evals/dataset.jsonl`. A prompt change that flips a route fails the trajectory test for the stand-in immediately, and fails your live notes when you re-run them.
- Dependencies are `uv.lock`. CI uses `--frozen`.

That is a model registry made of a git tag and an env var. It is enough until you fine-tune. When you fine-tune, MLflow's local UI (`mlflow ui`, from the [MLflow docs](https://mlflow.org/docs/latest/)) is the tool. You do not need it to ship this agent.

### Guardrails

`ops_agent/guardrails.py` is application policy, the kind you would later move behind a managed filter:

- Redact AWS access key ids that match `AKIA` plus 16 characters, and simple `password=` / `token=` assignments.
- Flag a few injection phrases.
- Prefix retrieved text with an untrusted-document banner.
- Cap length.

Run `lab/screen.py`. The example key from the AWS docs, `AKIAIOSFODNN7EXAMPLE`, is in the untrusted runbook so the test has something to redact. It is not a live credential.

These checks are brittle on purpose. They catch a demo and a class of accidents. They do not catch a determined injection. The allowlist is the control that still holds when the text is clever. IAM does not stop working because a wiki page asked nicely.

### Cost and latency

On this laptop the bill is time and battery. `ollama ps` shows what is resident. Unload a 14B model before you start a heavy Docker build. In a trace, split model time from tool time before you "optimize the prompt." A 15-second GitHub call will not move because you shortened the system prompt.

In a real AWS account the bill is tokens and a per-request price. You still split the latency the same way. You still cap tool output, because output tokens dominate when a log is echoed back into the next call.

### Security list

Keep this list with the code:

- Tools are read-only, except `rollout_restart`, which interrupts.
- kubectl is an argument list, an allowlist, and a context check.
- MCP servers you write do not write files.
- `.env` and `.kube/` are gitignored. `.env.example` has empty secrets.
- Hosted APIs, including LangSmith, Gemini, and Groq, are for public or invented data. The LangChain docs show provider strings such as `google_genai:` and `groq:`. This repo does not call them.
- Bind published ports to `127.0.0.1`.
- Assume tool output is hostile. The banner is the reminder. The allowlist is the enforcement.

Prompt injection through a retrieved page is the issue to respect. The model will sometimes follow it. Your process must not have a tool that can do the damage the page asks for.

## Hands-on

```bash
cd ~/agent-lab/ops-agent
uv run python ../course/08-production-llmops/lab/screen.py
uv run pytest -q
```

Read `.github/workflows/evals.yml` and match it to the table above. Then read the Dockerfile.

If you build the image, run the scripted greeting inside it and confirm the sentence from module 02. If you cannot build, reading the Dockerfile and passing `pytest` is enough for this module. Write down that the image build was not run.

## Verify it works

`screen.py` prints:

```text
redacted: True
flags: ['ignore-instructions']
```

`pytest` ends with passed tests and `1 skipped`. The skipped test is the live model.

The workflow file names `ubuntu-latest`, Python 3.12, `uv sync --frozen --extra dev --extra tracing`, and `pytest`. It does not contain `ollama pull`.

## Pitfalls

- `latest` as a model tag. You cannot explain a behavior change on Monday.
- A Dockerfile that `ollama pull`s during build on a Mac CI runner. You pay CPU time and you still do not have Metal.
- Logging full prompts to a shared logging vendor by default. Same rule as LangSmith.
- A guardrail regex you treat as a security boundary. Keep the boundary on the tool.
- Mounting `~/.kube/config` into the agent container "just to try describe." That file is the work cluster.

## Check yourself

1. Why is the model outside the image?
2. What does a green `agent-evals` workflow prove?
3. Why redact secrets in the tool output instead of asking the model not to repeat them?
4. What is the difference between this Dockerfile and `langgraph dockerfile`?

<details>
<summary>Answers</summary>

1. On a Mac the model has to run in the native Ollama app to use the GPU. The image should stay small and free of weights you did not intend to publish.
2. The offline suite passed on a clean install from the lockfile. It does not prove a live model's tool choice.
3. Because the model can repeat whatever it was given. Redaction removes the string before the model sees it. The model is not the control.
4. This Dockerfile is a plain Python process pointed at Ollama. `langgraph dockerfile` generates an Agent Server image based on `langchain/langgraph-api`. Different artifact, different operational contract.

</details>

## Further reading

- [LangGraph CLI](https://docs.langchain.com/langsmith/cli) (`dev`, `dockerfile`, `up`)
- [MLflow docs](https://mlflow.org/docs/latest/)
- [Evaluating AI Agents](https://www.deeplearning.ai/courses/evaluating-ai-agents)
- [Building effective agents](https://www.anthropic.com/research/building-effective-agents)

## What comes next

You have a local system you could operate. [Module 09](../09-aws-mapping/README.md) names the AWS service for each box. You still do not create any of them.
