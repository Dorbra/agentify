# 10 — Capstone: Ops Assistant

**Time:** 3 to 4 hours, most of it re-running what you already built.
**You finish with:** the seven milestones, checked, on one repo.

## Why this matters

A platform engineer is done when the path from a change to a signal is boring: edit, test, trace, roll forward or roll back. This capstone is that path for an agent. The assistant answers questions like "what is the CI status?" and "what is the runbook for CrashLoopBackOff?" It can look at a lab cluster. It cannot change that cluster unless you approve one specific restart. Every milestone below is a piece you can point at in a review.

The runbooks in git are fictional. Do not replace them with company documents and push.

## What you'll learn

- How the milestones map onto directories you already have.
- What "done" means when the model is optional and the tests are not.
- What you would say in a design review, using the module 09 table.

## Prerequisites

- Modules 00 through 09.
- `source ./lab.env` in the shell you use.

## The idea

```mermaid
flowchart LR
  m1[M1 create_agent] --> m2[M2 StateGraph]
  m2 --> m3[M3 runbooks]
  m3 --> m4[M4 MCP and kubectl]
  m2 --> m5[M5 approval]
  m4 --> m6[M6 traces and evals]
  m5 --> m6
  m6 --> m7[M7 CI and image]
```

| Milestone | Where it lives | Done when |
| --- | --- | --- |
| M1 Basic agent | `src/ops_agent/agent.py` | A scripted turn calls `latest_ci_runs` for a CI question and calls nothing for "Hi, who are you?" |
| M2 StateGraph and Studio | `src/ops_agent/graph.py`, `langgraph.json` | `show_graph.py` prints the loop, and a thread keeps both turns |
| M3 RAG | `src/ops_agent/rag/`, `runbooks/` | Ingest names `crashloopbackoff.md` as the top hit, and the tool output is marked untrusted |
| M4 MCP and kubectl | `mcp_server.py`, `tools/k8s.py` | MCP lists the two read-only tools. `delete` and `get secrets` are refused |
| M5 Human approval | `src/ops_agent/hitl.py` | Restart interrupts. Reject does not call kubectl. Approve does, and only on `kind-agent-lab` |
| M6 Tracing and evals | `tracing.py`, `evals/` | Phoenix is opt-in. `pytest evals` passes offline. One live row is optional |
| M7 CI and container | `.github/workflows/evals.yml`, `Dockerfile`, `docker-compose.yml` | The workflow runs pytest with no model pull. The image does not contain weights |

Cost of the capstone, if you stay inside the lab: $0. Ollama, kind, Chroma, and Phoenix are local. GitHub Actions on a public repo runs the offline job. The hidden cost is time. Do not put a large live eval on the runner.

Model on the M3: `qwen3:14b` when you want the best tool calls this set can do, `qwen3:8b` while you are editing. Hosted models via `init_chat_model` stay off this repo. If you try one on your own time, use invented data.

## Hands-on

From `ops-agent/`:

```bash
source ./lab.env
uv run python ../course/10-capstone/lab/milestones.py
uv run pytest -q
```

Then walk one question through the pieces, still on the stand-in:

```bash
OPS_AGENT_PROVIDER=scripted \
OPS_AGENT_QUESTION="What's the runbook for a pod in CrashLoopBackOff?" \
uv run python -m ops_agent.agent
```

You should see `search_runbooks`, then a tool message that starts with `UNTRUSTED DOCUMENT` and mentions `crashloopbackoff.md`.

If Ollama is running and you have pulled `qwen3:8b` or `qwen3:14b`, run the same question with `OPS_AGENT_PROVIDER` unset and read the trace if Phoenix is up. Write down whether the model called `search_runbooks`. That note is your first real eval result. A miss is a successful lab. Add the question to your live notes, not to the stand-in.

Optional, in this order, and skip any one you cannot run:

1. `kind create cluster --name agent-lab --kubeconfig "$KUBECONFIG"` and `kubectl config current-context`.
2. `uv run langgraph dev --host 127.0.0.1 --port 2024 --no-browser` and look at the `explicit` graph.
3. `docker compose up -d` and one traced turn.
4. `docker build -t ops-agent:local .` and the scripted greeting inside the container.

## Verify it works

`milestones.py` prints seven lines, all ending in `ok`:

```text
M1 agent graph: ok
M2 explicit graph: ok
M3 runbook hit: ok
M4 mcp server: ok
M5 approval graph: ok
M6 dataset rows: ok
M7 workflow file: ok
```

`pytest` passes, with the live test skipped.

The CrashLoopBackOff turn includes the tool name `search_runbooks` and the banner `UNTRUSTED DOCUMENT`.

## Pitfalls

- Declaring the capstone done because the stand-in is green and you never looked at a real model trace. Run one live question if you have the disk. If you do not, write "not run" and do not invent the result.
- Pointing kubectl at a work context for a more impressive demo.
- Committing `.env`, `.kube/`, or a Phoenix volume that captured a work prompt.
- Adding tools during the victory lap (`exec`, `apply`, a filesystem server on `$HOME`). The capstone is finished when the allowlist is boring.

## Check yourself

1. Which milestone is the approval gate, and which tool does it wrap?
2. What does M7's GitHub Actions job refuse to do?
3. Why is a green stand-in plus one live miss a better result than a green stand-in alone?
4. What do you say when someone asks where Knowledge Bases are in this repo?

<details>
<summary>Answers</summary>

1. M5, `hitl.py`, around `rollout_restart`.
2. It does not pull or run Ollama. It runs the offline suite from the lockfile.
3. Because the miss is evidence about the model. The stand-in cannot produce that evidence. Hiding the miss makes the next prompt edit blind.
4. They are not here. Chroma over `runbooks/` is the local stand-in. Module 09 is the map, and it does not create the AWS index.

</details>

## Further reading

You have the list already, in each module. The three worth rereading now that the code exists:

- [Building effective agents](https://www.anthropic.com/research/building-effective-agents)
- [LangGraph overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [What is Amazon Bedrock AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html)

## What comes next

Use the agent on fictional incidents until the traces bore you. Then read [module 11](../11-deploy-to-aws/README.md) as a design review. It shows the Terraform for a Bedrock Agent and for AgentCore, and it does not apply either one. The model line is still the swap in module 09. The cleanup commands for the laptop lab are at the end of [module 00](../00-setup-and-safety/README.md).
