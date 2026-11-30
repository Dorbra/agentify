"""Score one canned answer with the rubric judge. No model."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "ops-agent" / "src"))

from ops_agent.evals_lib import rubric_judge  # noqa: E402


def main() -> None:
    result = rubric_judge(
        "The pod is in CrashLoopBackOff because the process exits. See crashloopbackoff.md.",
        ["CrashLoopBackOff", "exits"],
    )
    print(f"score: {result['score']}")
    print(f"missing: {result['missing']}")
    if result["score"] != 1.0:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
