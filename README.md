# agentify

A free, local course for a DevOps engineer who wants to operate AI agents the way they already operate clusters: with an allowlist, a trace, a test, and a map to AWS that does not require an AWS account.

The runnable system is an ops assistant. It answers questions about public GitHub Actions runs, a folder of fictional runbooks, and a dedicated kind cluster. It is read-only unless you approve one Deployment restart. The model is Ollama on the laptop. Chroma, Phoenix, and the tests run on the laptop too. Hosted free tiers are named, optional, and off by default.

The course is in [`course/`](course/README.md). The assistant is in [`ops-agent/`](ops-agent/). The glossary is [`docs/glossary.md`](docs/glossary.md).

## Who it is for

You are comfortable with AWS, Kubernetes, Terraform, Docker, and GitHub Actions. Python is enough. The gap this repo fills is how an agent is built, run, watched, and evaluated, and which AWS service each of those boxes becomes later.

Plan on 3 to 5 hours a week. The path is about 6 weeks if you do it in the order below.

## The rule

No AWS account. No resources to create. No work data in a hosted API.

| You run this locally | It stands in for | Signup |
| --- | --- | --- |
| Ollama, Qwen3 | A Bedrock model | No |
| Chroma | Bedrock Knowledge Bases | No |
| `langgraph dev` | A managed agent runtime | Studio wants a LangSmith login. The API server does not. |
| Phoenix in Docker | A trace backend | No |
| pytest + a JSONL dataset | An eval gate | No |
| GitHub Actions on a public repo | CI | You already have it |

Optional, and not for work data: the LangSmith Developer plan (5,000 base traces a month, do not add a payment method), and any hosted model you call yourself. This repo does not call Gemini or Groq.

## Quick start

```bash
git clone https://github.com/Dorbra/agentify.git ~/agent-lab
cd ~/agent-lab/ops-agent
source ./lab.env
uv sync --extra dev --extra tracing
uv run pytest -q
OPS_AGENT_PROVIDER=scripted OPS_AGENT_QUESTION="Hi, who are you?" \
  uv run python -m ops_agent.agent
```

`lab.env` drops AWS credentials from that shell and points `KUBECONFIG` at a file that does not exist until you create a kind cluster. Install uv from the [installation page](https://docs.astral.sh/uv/getting-started/installation/) if you do not have it. The Ollama app is only required when you leave `OPS_AGENT_PROVIDER=scripted`. On a Mac, use the native app so the M3 GPU is actually used.

Start the course at [module 00](course/00-setup-and-safety/README.md). It has the license note for Docker Desktop, the Colima alternative, and the cleanup commands.

## Course map

| Module | Topic | Time | Outcome |
| --- | --- | --- | --- |
| [00](course/00-setup-and-safety/README.md) | Setup and safety on a work Mac | 1 hour | A shell that cannot see work AWS credentials or a work kube context |
| [01](course/01-llm-fundamentals/README.md) | Tokens, sampling, structured output, tool JSON | 2 to 3 hours | You can explain a tool call as a request your process executes |
| [01b](course/01b-harness-from-scratch/README.md) | An agent and a harness, written by hand | 1.5 to 2 hours | A system prompt, three local tools, and a loop you can read in one file |
| [02](course/02-first-agent/README.md) | The same loop inside `create_agent` | 2 to 3 hours | Milestone M1: a CLI agent with one CI tool |
| [03](course/03-langgraph/README.md) | State, edges, checkpoints, approval | 3 to 4 hours | Milestones M2 and M5: a visible graph and a paused restart |
| [04](course/04-rag-and-memory/README.md) | Chunking, Chroma, memory | 3 to 4 hours | Milestone M3: runbook search with sources |
| [05](course/05-tools-and-mcp/README.md) | MCP and an allowlisted kubectl | 2 to 3 hours | Milestone M4: a local MCP server and a read-only cluster tool |
| [06](course/06-observability/README.md) | Phoenix traces | 2 hours | Spans for model and tool calls, export off until you opt in |
| [07](course/07-evals/README.md) | Datasets, trajectory, judges | 2 to 3 hours | A regression test for tool choice |
| [08](course/08-production-llmops/README.md) | Image, CI, guardrails, injection | 2 to 3 hours | Milestone M7: the offline gate and a container without weights |
| [09](course/09-aws-mapping/README.md) | Bedrock, AgentCore, SageMaker | 1.5 to 2 hours | The map, and a model factory that refuses Bedrock |
| [10](course/10-capstone/README.md) | Ops Assistant, all seven milestones | 3 to 4 hours | One path from question to trace to test |
| [11](course/11-deploy-to-aws/README.md) | Deploy to AWS, read only | 3 to 4 hours | A Bedrock Agent and an AgentCore runtime, reviewed as Terraform. Nothing is applied. |

Weeks, if you want them: 00, 01, 01b, and 02, then 03, then 04, then 05, then 06–07, then 08–10. Week 1 is the long one because it includes the from-scratch harness. Module 11 is a later reading. It does not deploy anything.

## Safety

Source `ops-agent/lab.env` in every lab terminal. It:

- Sets `KUBECONFIG` to `ops-agent/.kube/agent-lab.yaml`.
- Unsets `AWS_PROFILE` and the AWS key variables.
- Points `AWS_CONFIG_FILE` and `AWS_SHARED_CREDENTIALS_FILE` at `/dev/null`.
- Sets `AWS_EC2_METADATA_DISABLED=true`.

The kind context, once the cluster exists, must be `kind-agent-lab`. Tools refuse anything else. `.env` and `.kube/` are gitignored. A personal GitHub token, if you add one, is fine-grained and read-only on public repositories. Phoenix listens on `127.0.0.1` only.

Docker Desktop is free for personal use, education, non-commercial open source, and companies under 250 employees and under $10 million in revenue. Otherwise use a licensed install or [Colima](https://github.com/abiosoft/colima). Details and cleanup are in [module 00](course/00-setup-and-safety/README.md).

## Repository layout

```
agentify/
├── README.md                 # this file
├── docs/glossary.md
├── course/                   # modules 00 to 11, plus 01b (11 is read-only AWS)
├── ops-agent/                # the assistant
│   ├── pyproject.toml
│   ├── uv.lock
│   ├── langgraph.json
│   ├── lab.env
│   ├── src/ops_agent/
│   ├── runbooks/
│   ├── evals/
│   └── tests/
└── .github/workflows/evals.yml
```

## AWS, when you are back in a work account

Read [module 09](course/09-aws-mapping/README.md) before you use this table. Nothing here is applied.

| Local | On AWS | What changes |
| --- | --- | --- |
| Ollama | Bedrock Converse | `ChatBedrockConverse` and an inference profile. Tools stay. |
| `langgraph dev`, the lab image | AgentCore Runtime | Where the process runs, and session isolation. |
| SQLite checkpointer | AgentCore Memory | Managed memory instead of a file. |
| Local MCP | AgentCore Gateway | APIs as MCP tools, with auth. |
| Token in `.env` | AgentCore Identity, Secrets Manager | A credential per user. |
| Chroma | Bedrock Knowledge Bases | S3 ingestion, managed vectors. Your chunks still matter. |
| Prompt and allowlist | Bedrock Guardrails and IAM | Filters plus authorization. The allowlist stays. |
| Phoenix | AgentCore Observability, CloudWatch | Same spans, different backend. |
| pytest | Those tests, plus Bedrock eval jobs | CI stays. Managed evals are extra. |

Bedrock Agents are a managed agent you configure. AgentCore runs code you wrote, including LangGraph. SageMaker and MLflow are the training-and-registry world. This assistant calls a model it did not train, so they stay adjacent.

The future swap, not executed anywhere in this repo:

```python
# from langchain_aws import ChatBedrockConverse
# model = ChatBedrockConverse(model_id="<inference-profile-id>", region_name="us-east-1")
```

## Versions

Locked and imported in this repo on 30 November 2026: langchain 1.5.2, langgraph 1.2.24, langchain-ollama 1.2.0, langchain-chroma 1.2.0, langgraph-cli 0.4.44, mcp 2.3.0, arize-phoenix-otel 0.17.3. Python 3.11 or newer. The full table is in the [glossary](docs/glossary.md).

`create_agent` is the current factory. MCP uses `langchain.mcp.MCPAdapter` (beta) and an MCP Python SDK 2 server. The older `langchain-mcp-adapters` 0.3 line pins `mcp` below 2, so it is not installed.

## Tests

`uv run pytest -q` inside `ops-agent/` does not need Ollama. One test is skipped unless `OLLAMA_LIVE=1`. The GitHub Actions workflow runs the same offline suite. It does not pull a model. Pulling Qwen on a CPU runner is slow and does not measure the model you will use on an M3.

Model download sizes, from the Ollama library: `qwen3:14b` 9.3GB, `qwen3:8b` 5.2GB, `qwen3:4b` 2.5GB, `qwen3:1.7b` 1.4GB, `nomic-embed-text` 274MB, `gpt-oss:20b` 14GB. All Qwen3 tags above are Q4_K_M.
