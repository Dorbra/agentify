import importlib.metadata
import shutil
import subprocess
from pathlib import Path

import pytest

from ops_agent.safety import lab_problems

ROOT = Path(__file__).resolve().parents[1]


def test_installed_versions_match_the_course():
    assert importlib.metadata.version("langchain").startswith("1.")
    assert importlib.metadata.version("langgraph").startswith("1.")
    assert importlib.metadata.version("langchain-ollama").startswith("1.")
    assert importlib.metadata.version("langchain-chroma").startswith("1.")
    assert importlib.metadata.version("mcp").startswith("2.")


def test_lab_env_clears_aws(tmp_path):
    if shutil.which("bash") is None:
        pytest.skip("bash is required to source lab.env")
    script = f"""
set -eu
export AWS_ACCESS_KEY_ID=should-disappear
export AWS_PROFILE=work
export AWS_SECRET_ACCESS_KEY=should-disappear
export AWS_SESSION_TOKEN=should-disappear
source "{ROOT / "lab.env"}"
python - <<'PY'
import os, sys
sys.path.insert(0, "src")
from ops_agent.safety import lab_problems
problems = lab_problems()
print("KUBECONFIG", os.environ["KUBECONFIG"])
if problems:
    print("\\n".join(problems))
    raise SystemExit(1)
PY
"""
    result = subprocess.run(
        ["bash", "-lc", script],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "agent-lab.yaml" in result.stdout
    assert lab_problems({})  # empty mapping is not a sourced lab


def test_tracing_symbol_imports():
    from phoenix.otel import register

    assert callable(register)
