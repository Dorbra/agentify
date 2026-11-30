"""Tools the agent is allowed to call."""

from ops_agent.tools.ci import latest_ci_runs
from ops_agent.tools.k8s import kubectl_readonly, rollout_restart
from ops_agent.tools.runbooks import search_runbooks

READ_ONLY_TOOLS = [latest_ci_runs, kubectl_readonly, search_runbooks]

__all__ = [
    "READ_ONLY_TOOLS",
    "kubectl_readonly",
    "latest_ci_runs",
    "rollout_restart",
    "search_runbooks",
]
