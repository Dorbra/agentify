"""Read-only GitHub Actions lookup. No writes, no private repos required."""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request

_REPO = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


def validate_repo(repo: str) -> str | None:
    if not _REPO.fullmatch(repo or ""):
        return "repo must look like 'owner/name' (public repository, one slash)"
    return None


def build_runs_url(repo: str, limit: int) -> str:
    capped = max(1, min(int(limit), 10))
    return f"https://api.github.com/repos/{repo}/actions/runs?per_page={capped}"


def _fetch(url: str, headers: dict[str, str]) -> dict:
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=15) as response:
        payload = json.load(response)
    if not isinstance(payload, dict):
        raise ValueError("GitHub response was not a JSON object")
    return payload


def latest_ci_runs_impl(repo: str, limit: int = 5) -> str:
    """Return the latest GitHub Actions runs for a public repo 'owner/name'."""
    error = validate_repo(repo)
    if error:
        return f"refused: {error}"
    url = build_runs_url(repo, limit)
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "ops-agent",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token := os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    try:
        data = _fetch(url, headers)
    except urllib.error.HTTPError as exc:
        return f"GitHub API error {exc.code}: {exc.reason}"
    except urllib.error.URLError as exc:
        return f"GitHub API unreachable: {exc.reason}"
    except TimeoutError:
        return "GitHub API timed out"
    runs = []
    for item in data.get("workflow_runs", [])[: max(1, min(int(limit), 10))]:
        runs.append(
            {
                "workflow": item.get("name"),
                "branch": item.get("head_branch"),
                "status": item.get("status"),
                "conclusion": item.get("conclusion"),
                "url": item.get("html_url"),
            }
        )
    return json.dumps(runs)


def _as_tool():
    from langchain.tools import tool

    @tool
    def latest_ci_runs(repo: str, limit: int = 5) -> str:
        """Return the latest GitHub Actions runs for a public repo given as 'owner/name'. Read-only."""
        return latest_ci_runs_impl(repo, limit)

    return latest_ci_runs


latest_ci_runs = _as_tool()
