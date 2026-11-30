from ops_agent.tools.k8s import CommandResult, kubectl_readonly_impl, rollout_restart_impl


def test_write_verbs_never_reach_kubectl():
    assert kubectl_readonly_impl("delete", "pods").startswith("refused")
    assert kubectl_readonly_impl("exec", "pods", name="api").startswith("refused")
    assert kubectl_readonly_impl("apply", "deployments").startswith("refused")


def test_secrets_are_not_a_readable_resource():
    text = kubectl_readonly_impl("get", "secrets")
    assert text.startswith("refused")
    assert "secret" in text


def test_missing_kubeconfig_refuses(monkeypatch):
    monkeypatch.delenv("KUBECONFIG", raising=False)
    assert kubectl_readonly_impl("get", "pods").startswith("refused: KUBECONFIG")


def test_non_lab_context_refuses(monkeypatch):
    monkeypatch.setenv("KUBECONFIG", "/tmp/agent-lab/agent-lab.yaml")

    def fake(cmd):
        return CommandResult(0, "prod-cluster\n", "")

    text = kubectl_readonly_impl("get", "pods", run=fake)
    assert "prod-cluster" in text
    assert text.startswith("refused")


def test_allowlisted_get_uses_the_lab_kubeconfig(monkeypatch):
    monkeypatch.setenv("KUBECONFIG", "/tmp/agent-lab/agent-lab.yaml")
    seen = []

    def fake(cmd):
        seen.append(cmd)
        if "current-context" in cmd:
            return CommandResult(0, "kind-agent-lab\n", "")
        return CommandResult(0, "pod/api-0\n", "")

    text = kubectl_readonly_impl("get", "pods", namespace="lab", run=fake)
    assert "api-0" in text
    assert seen[-1][:4] == ["kubectl", "--kubeconfig", "/tmp/agent-lab/agent-lab.yaml", "get"]
    assert "-n" in seen[-1] and "lab" in seen[-1]


def test_restart_is_a_separate_tool_and_still_checks_context(monkeypatch):
    monkeypatch.delenv("KUBECONFIG", raising=False)
    assert rollout_restart_impl("api").startswith("refused")
