# Ops Assistant

A read-only DevOps agent you run on your laptop. It can look up public GitHub Actions runs, search local runbooks, and run an allowlisted `kubectl` against a dedicated [kind](https://kind.sigs.k8s.io/) cluster. A restart of a Deployment is the only write, and it pauses for approval.

This is the capstone of the [agentify course](../course/README.md). The course explains each piece. This README is how you run the finished skeleton.

No AWS account. No cloud resources. The model is [Ollama](https://ollama.com/download) on the machine.

## Run it

From this directory, on the work laptop, source the guard first:

```bash
source ./lab.env
uv sync --extra dev --extra tracing
cp .env.example .env
uv run pytest -q
OPS_AGENT_PROVIDER=scripted OPS_AGENT_QUESTION="Hi, who are you?" uv run python -m ops_agent.agent
```

`OPS_AGENT_PROVIDER=scripted` uses a deterministic stand-in so the loop runs with no model download. Unset it, pull a model, and the same command calls Ollama:

```bash
ollama pull qwen3:8b          # faster; weeks 1 to 3
ollama pull qwen3:14b         # capstone default on a 32GB M3
ollama pull nomic-embed-text  # only when you switch embeddings to ollama
```

On a Mac, install the Ollama app so it uses the M3 GPU. Do not run the model inside Docker.

```bash
uv run python -m ops_agent.agent
uv run langgraph dev --host 127.0.0.1 --port 2024 --no-browser
```

`langgraph dev` serves the API on `http://127.0.0.1:2024` and prints a Studio URL. Studio signs in with a LangSmith account. Do not send work data there.

## Layout

```
ops-agent/
├── pyproject.toml
├── langgraph.json          # graphs: agent, explicit, approval
├── .env.example
├── lab.env                 # source this; it clears AWS vars
├── docker-compose.yml      # Phoenix on 127.0.0.1 only
├── Dockerfile              # agent process; model stays on the host
├── src/ops_agent/
│   ├── agent.py            # create_agent + read-only tools
│   ├── graph.py            # the same loop as a StateGraph
│   ├── hitl.py             # approval before rollout restart
│   ├── scripted.py         # CI stand-in, not a quality score
│   ├── tools/              # ci.py, k8s.py, runbooks.py
│   ├── rag/                # chunk, embed, Chroma
│   ├── mcp_server.py       # local read-only MCP server
│   └── tracing.py          # Phoenix, off unless you opt in
├── runbooks/               # fictional runbooks, safe to publish
├── evals/dataset.jsonl
└── tests/
```

## Make targets

| Target | What it does |
| --- | --- |
| `make install` | `uv sync` with dev and tracing extras |
| `make test` | unit tests and offline evals |
| `make agent` | one CLI turn, real Ollama if the provider is ollama |
| `make ingest` | index runbooks and print the top CrashLoopBackOff hit |
| `make studio` | `langgraph dev` on 127.0.0.1:2024 |
| `make lab-check` | source `lab.env` and run the safety check |
| `make clean-local` | delete local indexes and checkpoints inside this folder |

## Tests without a model

GitHub Actions on this public repo runs `pytest` with the scripted stand-in. Pulling a model on a CPU runner is slow and easy to time out, so CI does not measure Qwen. To measure the model on your machine:

```bash
OLLAMA_LIVE=1 OLLAMA_MODEL=qwen3:8b uv run pytest evals/test_live.py -q
```

## Tracing

```bash
docker compose up -d
# open http://127.0.0.1:6006
OPS_AGENT_TRACING=phoenix uv run python -m ops_agent.agent
```

Phoenix is bound to localhost. Leave `OPS_AGENT_TRACING` empty and the process exports nothing.

## Embeddings

`OPS_AGENT_EMBEDDINGS=hash` (the default) builds a lexical vector over the runbook tokens and stores it in Chroma. It is deterministic and needs no download. It does not understand synonyms. Set `OPS_AGENT_EMBEDDINGS=ollama` after `ollama pull nomic-embed-text` when you want semantic search.

## Safety

Read [module 00](../course/00-setup-and-safety/README.md). Short version: source `lab.env`, keep tools read-only, keep the kind context on `kind-agent-lab`, and do not put company runbooks in this public repo.
