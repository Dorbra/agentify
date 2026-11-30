"""Allowlisted kubectl. Read-only, plus one restart that the approval graph gates."""

from __future__ import annotations

import os
import re
import subprocess

ALLOWED_VERBS = frozenset({"get", "describe", "logs"})
ALLOWED_RESOURCES = frozenset(
    {
        "pod",
        "pods",
        "deployment",
        "deployments",
        "deploy",
        "service",
        "services",
        "svc",
        "node",
        "nodes",
        "event",
        "events",
        "namespace",
        "namespaces",
        "ns",
    }
)
DENIED_RESOURCES = frozenset(
    {"secret", "secrets", "configmap", "configmaps", "cm"}
)
_NAME = re.compile(r"^[a-z0-9]([-a-z0-9]*[a-z0-9])?$")
LAB_CONTEXT = "kind-agent-lab"


class CommandResult:
    def __init__(self, returncode: int, stdout: str, stderr: str) -> None:
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


def _run(cmd: list[str]) -> CommandResult:
    completed = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    return CommandResult(completed.returncode, completed.stdout, completed.stderr)


def _valid_dns_label(value: str) -> bool:
    return bool(value) and len(value) <= 63 and bool(_NAME.fullmatch(value))


def current_context(run=None) -> tuple[str | None, str | None]:
    """Return (context, error). Refuses to run when KUBECONFIG is unset."""
    if run is None:
        run = _run
    kubeconfig = os.environ.get("KUBECONFIG", "")
    if not kubeconfig:
        return None, "refused: KUBECONFIG is unset. Source lab.env first."
    if not kubeconfig.endswith("agent-lab.yaml"):
        return None, f"refused: KUBECONFIG {kubeconfig!r} is not the lab file."
    result = run(["kubectl", "--kubeconfig", kubeconfig, "config", "current-context"])
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "kubectl failed").strip()
        return None, f"refused: could not read the lab context ({detail})"
    return result.stdout.strip(), None


def _require_lab_context(run=_run) -> str | None:
    context, error = current_context(run)
    if error:
        return error
    if context != LAB_CONTEXT:
        return f"refused: context is {context!r}, expected {LAB_CONTEXT!r}."
    return None


def kubectl_readonly_impl(
    verb: str,
    resource: str,
    name: str = "",
    namespace: str = "default",
    run=None,
) -> str:
    """Run get, describe, or logs. Anything else is refused before kubectl starts."""
    if run is None:
        run = _run
    verb = (verb or "").strip().lower()
    resource = (resource or "").strip().lower()
    if verb not in ALLOWED_VERBS:
        return (
            f"refused: verb {verb!r} is not allowlisted. "
            "Allowed verbs: get, describe, logs."
        )
    if resource in DENIED_RESOURCES or resource not in ALLOWED_RESOURCES:
        return f"refused: resource {resource!r} is not allowlisted."
    if name and not _valid_dns_label(name):
        return "refused: name is not a DNS label."
    if namespace and not _valid_dns_label(namespace):
        return "refused: namespace is not a DNS label."
    blocked = _require_lab_context(run)
    if blocked:
        return blocked
    kubeconfig = os.environ["KUBECONFIG"]
    if verb == "logs":
        if not name:
            return "refused: logs requires a pod name."
        cmd = ["kubectl", "--kubeconfig", kubeconfig, "logs", name, "-n", namespace]
    elif name:
        cmd = ["kubectl", "--kubeconfig", kubeconfig, verb, f"{resource}/{name}", "-n", namespace]
    else:
        cmd = ["kubectl", "--kubeconfig", kubeconfig, verb, resource, "-n", namespace]
    result = run(cmd)
    output = (result.stdout or result.stderr or "").strip()
    if result.returncode != 0:
        return f"kubectl exited {result.returncode}: {output}"
    from ops_agent.guardrails import cap_text, redact_secrets

    return cap_text(redact_secrets(output or "(no output)"))


def rollout_restart_impl(deployment: str, namespace: str = "default", run=None) -> str:
    """Restart one Deployment. The approval graph must interrupt before this runs."""
    if run is None:
        run = _run
    if not _valid_dns_label(deployment) or not _valid_dns_label(namespace):
        return "refused: deployment and namespace must be DNS labels."
    blocked = _require_lab_context(run)
    if blocked:
        return blocked
    kubeconfig = os.environ["KUBECONFIG"]
    cmd = [
        "kubectl",
        "--kubeconfig",
        kubeconfig,
        "rollout",
        "restart",
        f"deployment/{deployment}",
        "-n",
        namespace,
    ]
    result = run(cmd)
    output = (result.stdout or result.stderr or "").strip()
    if result.returncode != 0:
        return f"kubectl exited {result.returncode}: {output}"
    return output or f"restart requested for deployment/{deployment} in {namespace}"


def _as_tools():
    from langchain.tools import tool

    @tool
    def kubectl_readonly(verb: str, resource: str, name: str = "", namespace: str = "default") -> str:
        """Read-only kubectl against the lab kind cluster. verb is get, describe, or logs."""
        return kubectl_readonly_impl(verb, resource, name, namespace)

    @tool
    def rollout_restart(deployment: str, namespace: str = "default") -> str:
        """Restart a Deployment in the lab kind cluster. Requires human approval first."""
        return rollout_restart_impl(deployment, namespace)

    return kubectl_readonly, rollout_restart


kubectl_readonly, rollout_restart = _as_tools()
