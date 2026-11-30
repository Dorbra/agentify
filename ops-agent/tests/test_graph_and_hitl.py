from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from ops_agent.graph import build_explicit_graph, open_sqlite_saver
from ops_agent.hitl import build_approval_graph
from ops_agent.scripted import ScriptedChatModel
from ops_agent.tools import READ_ONLY_TOOLS
from ops_agent.tools.k8s import CommandResult


def test_explicit_graph_matches_the_tool_loop():
    graph = build_explicit_graph(model=ScriptedChatModel(), tools=READ_ONLY_TOOLS)
    result = graph.invoke(
        {"messages": [{"role": "user", "content": "Show pods in the default namespace"}]}
    )
    names = [call["name"] for m in result["messages"] for call in (getattr(m, "tool_calls", None) or [])]
    assert names == ["kubectl_readonly"]
    assert any(m.type == "tool" for m in result["messages"])


def test_checkpointer_keeps_both_turns():
    graph = build_explicit_graph(
        model=ScriptedChatModel(),
        tools=READ_ONLY_TOOLS,
        checkpointer=InMemorySaver(),
    )
    config = {"configurable": {"thread_id": "thread-1"}}
    graph.invoke({"messages": [{"role": "user", "content": "Hi, who are you?"}]}, config)
    result = graph.invoke({"messages": [{"role": "user", "content": "Thanks, that's all"}]}, config)
    humans = [m for m in result["messages"] if m.type == "human"]
    assert len(humans) == 2


def test_sqlite_checkpointer_reloads_thread(tmp_path):
    saver = open_sqlite_saver(tmp_path / "threads.sqlite")
    graph = build_explicit_graph(
        model=ScriptedChatModel(),
        tools=READ_ONLY_TOOLS,
        checkpointer=saver,
    )
    config = {"configurable": {"thread_id": "sqlite-1"}}
    graph.invoke({"messages": [{"role": "user", "content": "Hi, who are you?"}]}, config)
    snapshot = graph.get_state(config)
    assert any(m.type == "human" for m in snapshot.values["messages"])


def test_restart_interrupts_and_runs_only_after_approval(monkeypatch):
    seen: list[list[str]] = []

    def fake(cmd):
        seen.append(list(cmd))
        if "current-context" in cmd:
            return CommandResult(0, "kind-agent-lab\n", "")
        return CommandResult(0, "deployment.apps/api restarted\n", "")

    monkeypatch.setattr("ops_agent.tools.k8s._run", fake)
    monkeypatch.setenv("KUBECONFIG", "/tmp/agent-lab/agent-lab.yaml")
    graph = build_approval_graph(model=ScriptedChatModel(), checkpointer=InMemorySaver())
    config = {"configurable": {"thread_id": "approve-1"}}
    paused = graph.invoke(
        {"messages": [{"role": "user", "content": "Restart deployment api in namespace lab"}]},
        config,
        version="v2",
    )
    assert paused.interrupts
    assert not any("restart" in part for cmd in seen for part in cmd)

    finished = graph.invoke(
        Command(resume={"decisions": [{"type": "approve"}]}),
        config,
        version="v2",
    )
    assert any("restart" in part for cmd in seen for part in cmd)
    assert finished.interrupts == ()
    assert "restart" in finished.value["messages"][-1].content.lower()


def test_rejected_restart_does_not_call_kubectl(monkeypatch):
    seen: list[list[str]] = []

    def fake(cmd):
        seen.append(list(cmd))
        return CommandResult(0, "kind-agent-lab\n", "")

    monkeypatch.setattr("ops_agent.tools.k8s._run", fake)
    monkeypatch.setenv("KUBECONFIG", "/tmp/agent-lab/agent-lab.yaml")
    graph = build_approval_graph(model=ScriptedChatModel(), checkpointer=InMemorySaver())
    config = {"configurable": {"thread_id": "reject-1"}}
    graph.invoke(
        {"messages": [{"role": "user", "content": "Restart deployment api in namespace lab"}]},
        config,
        version="v2",
    )
    graph.invoke(
        Command(resume={"decisions": [{"type": "reject"}]}),
        config,
        version="v2",
    )
    assert not any("restart" in part for cmd in seen for part in cmd)
