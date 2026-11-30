"""Keep unit tests and offline evals off the network and off real clusters."""

from __future__ import annotations

import pytest

from ops_agent.tools.k8s import CommandResult


@pytest.fixture(autouse=True)
def offline_externals(monkeypatch, request):
    if request.node.get_closest_marker("live"):
        return

    def fake_fetch(url, headers):
        return {
            "workflow_runs": [
                {
                    "name": "CI",
                    "head_branch": "main",
                    "status": "completed",
                    "conclusion": "success",
                    "html_url": "https://example.test/run",
                }
            ]
        }

    def fake_run(cmd):
        if "current-context" in cmd:
            return CommandResult(0, "kind-agent-lab\n", "")
        if "restart" in cmd:
            return CommandResult(0, "deployment restarted\n", "")
        return CommandResult(0, "NAME READY STATUS\napi-0 1/1 Running\n", "")

    monkeypatch.setattr("ops_agent.tools.ci._fetch", fake_fetch)
    monkeypatch.setattr("ops_agent.tools.k8s._run", fake_run)
    monkeypatch.setenv("KUBECONFIG", "/tmp/agent-lab/agent-lab.yaml")
    monkeypatch.setenv("OPS_AGENT_EMBEDDINGS", "hash")
