# 00 — Setup and safety on a work Mac

**Time:** about 1 hour.
**You finish with:** one folder, one virtualenv, a kubeconfig that can only point at a lab cluster, and a shell where AWS credentials are gone.

## Why this matters

You already treat production credentials as a blast radius. An agent makes that radius larger, because a model chooses which command runs. Before any model is involved, the shell itself should be unable to see the work AWS account or a work Kubernetes context.

The failure this module prevents is a tutorial command that "just works" because `boto3` found `AWS_PROFILE=work` or `kubectl` was still on the prod context. Disconnecting the VPN blocks the network. It does not clear credentials that are already on the laptop.

## What you'll learn

- Where the lab lives, and why it has its own virtualenv.
- How `lab.env` unsets AWS variables and pins `KUBECONFIG`.
- Docker Desktop's license, and Colima as the free engine.
- What you are allowed to install on a company Mac, and how you delete the lab later.

## Prerequisites

- A MacBook Pro M3 with 32GB, or any machine where you can install the tools below. The memory notes assume that Mac.
- Permission from your company to install Ollama, uv, kind, and a container engine. Ask before you install.
- Git, and a personal GitHub account that is not your work account.

## The idea

Treat `~/agent-lab` as a scratch account on the same laptop. Same kernel, different config files.

```mermaid
flowchart LR
  subgraph laptop [Work laptop]
    work[Work shell<br/>work kubeconfig, work AWS profile]
    lab[Lab shell<br/>source lab.env]
  end
  work --> workAws[Work AWS and clusters]
  lab --> kind[kind context kind-agent-lab]
  lab --> ollama[Ollama on 127.0.0.1:11434]
  lab -. no credentials .-> workAws
```

A DevOps analogy: `lab.env` is a workspace-scoped profile, the way you already use a separate `KUBECONFIG` for a break-glass cluster instead of merging it into the kubeconfig your day job uses.

### What you install

| Tool | Role | Notes |
| --- | --- | --- |
| [uv](https://docs.astral.sh/uv/getting-started/installation/) | Python env and installer | The venv stays inside the repo (`.venv`). |
| [Ollama app](https://ollama.com/download) | Local models, Metal on the M3 | Do not run Ollama in Docker on a Mac. The VM has no GPU, so inference falls back to CPU. |
| kind | Disposable Kubernetes | One cluster, name `agent-lab`. |
| Docker Desktop or [Colima](https://github.com/abiosoft/colima) | Runs kind and Phoenix | See the license note below. |

Docker Desktop is free for personal use, education, non-commercial open source, and small businesses with fewer than 250 employees **and** under $10 million in annual revenue. Larger companies need a paid subscription. If work already licenses Docker Desktop, use that install. Otherwise use Colima. The license text is the [Docker Desktop license agreement](https://docs.docker.com/subscription-billing/desktop-license/).

### Memory, so the M3 stays usable

These download sizes are from the Ollama library pages (checked November 2026):

| Model | Download | Use it for |
| --- | --- | --- |
| `qwen3:14b` (Q4_K_M, 14.8B) | 9.3GB | Capstone default. Best tool-calling of the set that still leaves room for Docker. |
| `qwen3:8b` (Q4_K_M, 8.2B) | 5.2GB | Weeks 1 to 3. Faster iteration. |
| `qwen3:4b` / `qwen3:1.7b` (Q4_K_M) | 2.5GB / 1.4GB | Quick tests. Tool calls get less reliable as the model gets smaller. |
| `gpt-oss:20b` | 14GB | Optional comparison later. Tight if Docker and an IDE are open. |
| `nomic-embed-text` | 274MB | Embeddings, when you leave the lexical index. |

A planning budget, not a benchmark: macOS plus a browser and an IDE often sit around 8 to 10GB, a Docker VM around 4 to 6GB, and `qwen3:14b` around 10 to 12GB with a modest context. That fits in 32GB if you do not load two large models. Check with `ollama ps`. Unload with `ollama stop <model>`.

Python code on the host talks to `http://127.0.0.1:11434`. A container that must reach Ollama uses `http://host.docker.internal:11434`. Leave Ollama on `127.0.0.1`. Do not set `OLLAMA_HOST=0.0.0.0`.

## Hands-on

### 1. Clone into the lab folder

Use a personal GitHub identity for this repo. Set the email on this repo only:

```bash
git clone https://github.com/Dorbra/agentify.git ~/agent-lab
cd ~/agent-lab
git config user.email "you@your-personal-email"
git config user.name "Your Name"
```

Do not reuse a work SSH key or a work token for pushes.

### 2. Install uv and create the venv

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
cd ~/agent-lab/ops-agent
uv sync --extra dev --extra tracing
```

If that installer changes, use the command on the [uv installation page](https://docs.astral.sh/uv/getting-started/installation/).

### 3. Source the guard in every lab terminal

`ops-agent/lab.env` changes to that directory, points `KUBECONFIG` at `ops-agent/.kube/agent-lab.yaml`, unsets `AWS_PROFILE` and the AWS key variables, points the AWS config files at `/dev/null`, and sets `AWS_EC2_METADATA_DISABLED=true` so botocore does not call the instance metadata service.

```bash
cd ~/agent-lab/ops-agent
source ./lab.env
uv run python ../course/00-setup-and-safety/lab/check_lab.py
```

### 4. Optional: the kind cluster

You do not need Kubernetes until module 05. When you do:

```bash
kind create cluster --name agent-lab --kubeconfig "$KUBECONFIG"
kubectl config current-context
```

The context must be `kind-agent-lab`. If it is anything else, stop.

### 5. A personal read-only GitHub token, later

Leave `GITHUB_TOKEN` empty until the public rate limit annoys you. Then create a fine-grained personal access token on your personal account, limited to public repositories, with read access to Actions. Put it in `ops-agent/.env`, which is gitignored. Never copy a work token into this file.

### 6. Ollama, when you are ready for a real model

Install the macOS app from [ollama.com/download](https://ollama.com/download). Then:

```bash
ollama pull qwen3:8b
```

Modules 01b and 02 run without this pull. Both use a scripted stand-in.

## Verify it works

```bash
cd ~/agent-lab/ops-agent
source ./lab.env
uv run python ../course/00-setup-and-safety/lab/check_lab.py
```

Expected:

```text
agent-lab root: /Users/you/agent-lab/ops-agent
KUBECONFIG=/Users/you/agent-lab/ops-agent/.kube/agent-lab.yaml
AWS credential variables unset; AWS config files pointed at /dev/null
Next, if you use Kubernetes in this lab: kubectl config current-context
Expected context once the cluster exists: kind-agent-lab
lab check passed
kind cluster not created yet. That is fine until the Kubernetes lab.
```

After you create the cluster, the last line becomes `context: kind-agent-lab`.

`uv run pytest -q` from `ops-agent/` should pass, with one skipped live test. That skipped test is the real model. CI skips it too.

## Pitfalls

- Sourcing `lab.env` only affects that shell. A new terminal is unprotected until you source it again.
- `kubectl config use-context` in a shell that forgot `KUBECONFIG` edits the work kubeconfig. The check script is there so you notice.
- Docker Desktop on a company Mac can be a license violation even when the installer succeeds. Confirm the license or use Colima.
- Installing Ollama with `docker run ollama` on a Mac feels convenient and then runs on CPU. Use the app.
- Copying a company runbook into `runbooks/` and pushing it publishes it. The runbooks in git are fictional on purpose.

## Check yourself

1. Why does unplugging the VPN not make this lab safe by itself?
2. What must `kubectl config current-context` print after the cluster exists?
3. Why is the Ollama process on the host, while Phoenix is in Docker?
4. Where does a personal GitHub token go, and what scope does it have?

<details>
<summary>Answers</summary>

1. Work credentials and kube contexts are already on disk. A model-driven command can use them with no VPN.
2. `kind-agent-lab`.
3. The native app can use the M3 GPU. Docker on macOS cannot. Phoenix is a UI, not a model, so a container is fine, and its ports are published on `127.0.0.1` only.
4. In `ops-agent/.env` (gitignored). Fine-grained, personal account, public repositories, read-only. Never a work token.

</details>

## Further reading

- [uv installation](https://docs.astral.sh/uv/getting-started/installation/)
- [Ollama download](https://ollama.com/download)
- [kind quick start](https://kind.sigs.k8s.io/docs/user/quick-start/)
- [Colima](https://github.com/abiosoft/colima)
- [Docker Desktop license](https://docs.docker.com/subscription-billing/desktop-license/)

## What comes next

[Module 01](../01-llm-fundamentals/README.md) is the model call itself: tokens, sampling, and why a tool call is just JSON your code executes. The shell you just built is the one you use for every later module.

## Cleanup, when the whole lab is done

From a lab shell:

```bash
kind delete cluster --name agent-lab --kubeconfig "$KUBECONFIG"
docker rm -f phoenix
ollama rm qwen3:14b qwen3:8b qwen3:4b qwen3:1.7b nomic-embed-text
```

`ops-agent/scripts/cleanup.sh` deletes generated files inside the repo (the index, checkpoints) and prints the commands above. It does not delete `~/agent-lab` and it does not touch Ollama unless you pass `--models`.

Then remove the checkout, quit the Ollama app if you want the disk back, and revoke the personal token in GitHub settings. `colima delete` only if you created a Colima VM for this lab.
