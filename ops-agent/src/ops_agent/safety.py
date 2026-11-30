"""Checks for the work-laptop lab shell. See course/00-setup-and-safety."""

from __future__ import annotations

import os
import shutil
import subprocess

AWS_KEYS = (
    "AWS_PROFILE",
    "AWS_DEFAULT_PROFILE",
    "AWS_ACCESS_KEY_ID",
    "AWS_SECRET_ACCESS_KEY",
    "AWS_SESSION_TOKEN",
    "AWS_SECURITY_TOKEN",
)
LAB_CONTEXT = "kind-agent-lab"


def lab_problems(env: dict[str, str] | None = None) -> list[str]:
    values = os.environ if env is None else env
    problems: list[str] = []
    for key in AWS_KEYS:
        if values.get(key):
            problems.append(f"{key} is set")
    if values.get("AWS_CONFIG_FILE") != "/dev/null":
        problems.append("AWS_CONFIG_FILE is not /dev/null")
    if values.get("AWS_SHARED_CREDENTIALS_FILE") != "/dev/null":
        problems.append("AWS_SHARED_CREDENTIALS_FILE is not /dev/null")
    if values.get("AWS_EC2_METADATA_DISABLED") != "true":
        problems.append("AWS_EC2_METADATA_DISABLED is not true")
    kubeconfig = values.get("KUBECONFIG", "")
    if not kubeconfig.endswith("agent-lab.yaml"):
        problems.append(f"KUBECONFIG {kubeconfig!r} does not end with agent-lab.yaml")
    host = values.get("OLLAMA_HOST", "")
    if host.startswith("0.0.0.0"):
        problems.append("OLLAMA_HOST is bound to all interfaces")
    return problems


def context_note(kubeconfig: str | None = None) -> str:
    path = kubeconfig if kubeconfig is not None else os.environ.get("KUBECONFIG", "")
    if not path or not os.path.exists(path):
        return "kind cluster not created yet. That is fine until the Kubernetes lab."
    if shutil.which("kubectl") is None:
        return "kubectl is not on PATH. Install it before the Kubernetes lab."
    result = subprocess.run(
        ["kubectl", "config", "current-context"],
        capture_output=True,
        text=True,
        check=False,
    )
    context = result.stdout.strip() or result.stderr.strip()
    if context != LAB_CONTEXT:
        return f"context is {context!r}, expected {LAB_CONTEXT!r}"
    return f"context: {context}"
