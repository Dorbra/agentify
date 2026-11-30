"""The published GitHub workflows must not apply Terraform."""

from pathlib import Path


def test_github_workflows_do_not_apply_terraform():
    root = Path(__file__).resolve().parents[2] / ".github" / "workflows"
    assert root.is_dir()
    for path in root.glob("*.yml"):
        text = path.read_text(encoding="utf-8").lower()
        assert "terraform apply" not in text, path.name
        assert "terraform destroy" not in text, path.name
