import json

from ops_agent.tools.ci import build_runs_url, latest_ci_runs_impl, validate_repo


def test_repo_must_be_owner_slash_name():
    assert validate_repo("hashicorp/terraform") is None
    assert validate_repo("../etc/passwd") is not None
    assert validate_repo("only-one-word") is not None
    assert validate_repo("a/b/c") is not None
    assert latest_ci_runs_impl("a/b/c").startswith("refused")


def test_limit_is_capped_in_the_url():
    assert "per_page=10" in build_runs_url("hashicorp/terraform", 500)
    assert "per_page=1" in build_runs_url("hashicorp/terraform", 0)


def test_parses_workflow_runs(monkeypatch):
    def fake_fetch(url, headers):
        assert url.startswith("https://api.github.com/repos/hashicorp/terraform/actions/runs")
        assert headers["User-Agent"] == "ops-agent"
        return {
            "workflow_runs": [
                {
                    "name": "CI",
                    "head_branch": "main",
                    "status": "completed",
                    "conclusion": "failure",
                    "html_url": "https://example.test/run/1",
                }
            ]
        }

    monkeypatch.setattr("ops_agent.tools.ci._fetch", fake_fetch)
    payload = json.loads(latest_ci_runs_impl("hashicorp/terraform", 5))
    assert payload[0]["conclusion"] == "failure"
    assert payload[0]["workflow"] == "CI"
