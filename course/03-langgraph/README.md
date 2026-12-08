# 03 — LangGraph: state, nodes, edges, checkpoints, approval

**Time:** 3 to 4 hours.
**You finish with:** capstone milestones M2 and M5. The agent loop written as a `StateGraph`, a SQLite checkpoint, and a restart that does not run until you approve it.

## Why this matters

`create_agent` is the right way to get a loop on day one. It is a poor way to debug one. When a run goes wrong you want the same things you want from a Step Functions execution: the state at each step, which branch was taken, and a way to stop before the dangerous task. LangGraph is that execution model. State is the input and output of every node. A checkpointer is the execution history, keyed by a thread id the way a Step Functions execution has an id. An interrupt is a manual approval step.

You also need this model before module 06. A trace is much easier to read when you already know the nodes.

## What you'll learn

- `StateGraph`, `MessagesState`, conditional edges, `ToolNode`.
- `thread_id`, `InMemorySaver`, and `SqliteSaver`.
- `interrupt` via `HumanInTheLoopMiddleware`, and `Command(resume=...)`.
- `langgraph dev` and what Studio is for.

## Prerequisites

- [Module 02](../02-first-agent/README.md). You can run the scripted agent.
- `uv sync --extra dev` so `langgraph` and `langgraph-cli` are installed.

## The idea

A graph is a set of nodes and a policy for which node runs next. The explicit agent in `ops_agent/graph.py` has two nodes:

```mermaid
flowchart TD
  startNode([start]) --> model[model]
  model -->|tool calls| tools[tools]
  model -->|no tool calls| endNode([end])
  tools --> model
```

`MessagesState` holds the conversation. Returning `{"messages": [new]}` appends, because the state uses a reducer (`add_messages`), the way a list in a pipeline accumulates artifacts instead of replacing them. `tools_condition` reads the last assistant message and chooses the `tools` node or the end.

`build_explicit_graph` is the same policy as `create_agent` and as the `for` loop in [module 01b](../01b-harness-from-scratch/README.md), written out so you can see the nodes. `langgraph.json` exposes both: `agent` is `create_agent`, `explicit` is this graph.

### Checkpoints

Without a checkpointer, state dies when `invoke` returns. With one, you pass a thread id and the next `invoke` on that id continues the same conversation.

`InMemorySaver` is for tests and for a single process. `SqliteSaver` writes a file. The constructor this repo uses is the one in the LangGraph reference: a `sqlite3.Connection` with `check_same_thread=False`. It is a local, single-process saver. LangGraph's own docs describe it as a fit for demos, and point at Postgres when you actually have concurrent writers. You do not need Postgres on a laptop.

```bash
uv run python ../course/03-langgraph/lab/checkpoint_demo.py
```

### Human approval

The read-only agent has no write tool. The approval graph in `ops_agent/hitl.py` adds `rollout_restart` and wraps the agent in `HumanInTheLoopMiddleware`:

```python
HumanInTheLoopMiddleware(
    interrupt_on={
        "rollout_restart": {"allowed_decisions": ["approve", "reject"]},
    },
)
```

Read-only tools are absent from `interrupt_on`, so they run. `rollout_restart` pauses. You need a checkpointer, because the pause is a saved state, and you need a `thread_id`, because that is how the runtime finds the state again.

Resume with the current batched shape (LangChain 1.5):

```python
from langgraph.types import Command

graph.invoke(
    Command(resume={"decisions": [{"type": "approve"}]}),
    config,
    version="v2",
)
```

`version="v2"` makes `invoke` return a `GraphOutput` with `.interrupts` and `.value`. The default return is still a dict of state. This course uses `v2` for the approval path because that is what the human-in-the-loop docs show. Per-call interrupts (`interrupt_mode="per_call"`) are documented as the style LangChain expects to become the default later. The lab uses the default batched mode so the resume payload stays a single `decisions` list.

Rejecting does not call `kubectl`. The middleware writes a tool message itself and the model continues. Approving runs the tool, which still checks that the context is `kind-agent-lab`. Approval is not a substitute for the allowlist. It is a second gate, the way a pipeline approval does not replace IAM.

### Studio

`langgraph dev` starts an in-memory API server. From the [local server docs](https://docs.langchain.com/oss/python/langgraph/local-server): the API is on `http://127.0.0.1:2024`, and the log prints a Studio URL on `smith.langchain.com`. Studio needs a LangSmith account. Use it on public or made-up data. The server binds to localhost when you pass `--host 127.0.0.1`. Safari often cannot call localhost from the hosted Studio page; the CLI's `--tunnel` flag is the documented workaround. This lab does not need the tunnel if you use Chrome or if you only use the API.

```bash
cd ~/agent-lab/ops-agent
source ./lab.env
uv run langgraph dev --host 127.0.0.1 --port 2024 --no-browser
```

The three graph ids in `langgraph.json` are `agent`, `explicit`, and `approval`.

## Hands-on

1. Print the graph:

```bash
uv run python ../course/03-langgraph/lab/show_graph.py
```

2. Run the checkpoint demo and confirm both user turns are in the second result.
3. Read `tests/test_graph_and_hitl.py`. That test is the spec for the approval gate: a restart interrupts, `kubectl rollout restart` is not in the command list yet, approve runs it, reject does not.
4. Start `langgraph dev` and open the printed Studio URL only if you are comfortable sending the prompt to LangSmith. The graph view is the point. The prompt can be the fictional "show pods" question.

## Verify it works

`show_graph.py` prints a Mermaid flowchart whose nodes include `__start__`, `model`, `tools`, and `__end__`, with a dashed edge from `model` to `tools` and a solid edge from `tools` back to `model`.

Checkpoint demo, last lines:

```text
turns: 2
```

Approval, scripted, with kubectl stubbed the way the test stubs it:

```text
interrupts: 1
tool: rollout_restart
decisions: ['approve', 'reject']
Checked with rollout_restart. Result:
deployment.apps/api restarted
```

You produce that transcript with:

```bash
uv run pytest tests/test_graph_and_hitl.py -q
```

A failure that says the context is not `kind-agent-lab` means the tool ran and the context check held. Fix the kubeconfig before you look at the model.

## Pitfalls

- Invoking a checkpointer graph without a `thread_id`. The runtime cannot store or resume the state.
- Reusing one `thread_id` for unrelated questions and then wondering why yesterday's tool result is still in the window. A thread is a session. Start a new id for a new session.
- Calling `interrupt` or the middleware and then using a process-local saver in a second process. The second process has no memory of the first. Use the SQLite file if you need that.
- Treating Studio as local-only. The API server is local. The Studio UI is hosted, and the prompts you type there are sent to LangSmith.
- Approving a restart against the work context. `rollout_restart` refuses any context other than `kind-agent-lab`, and it refuses to run at all when `KUBECONFIG` is unset. Keep it that way.

## Check yourself

1. What is the difference between `InMemorySaver` and `SqliteSaver`?
2. Why does the approval graph require a checkpointer even though the read-only graph does not?
3. What does reject do to `kubectl`?
4. Which graph id in `langgraph.json` is the hand-written loop?

<details>
<summary>Answers</summary>

1. `InMemorySaver` keeps checkpoints in RAM and loses them when the process exits. `SqliteSaver` writes them to a SQLite file on this machine. Neither is a multi-writer production database.
2. An interrupt saves the state and waits. Without a saver and a thread id there is nothing to resume.
3. The tool does not run. The middleware records the rejection and the model continues from that message.
4. `explicit`, from `ops_agent/graph.py:graph`.

</details>

## Further reading

- [LangGraph overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [Human-in-the-loop middleware](https://docs.langchain.com/oss/python/langchain/human-in-the-loop)
- [Run a local server](https://docs.langchain.com/oss/python/langgraph/local-server)
- [Studio](https://docs.langchain.com/oss/python/langgraph/studio)
- [Introduction to LangGraph](https://academy.langchain.com/courses/intro-to-langgraph) (LangChain Academy)
- [AI Agents in LangGraph](https://www.deeplearning.ai/courses/ai-agents-in-langgraph) (DeepLearning.AI)

## What comes next

The agent can talk and it can pause. It still only knows what is in the prompt and what the tools return. [Module 04](../04-rag-and-memory/README.md) adds your runbooks, and the rule for how much of them is allowed into the window.
