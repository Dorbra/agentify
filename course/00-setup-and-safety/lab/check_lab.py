#!/usr/bin/env python3
"""Exit 0 when this shell looks like the agent lab. Run after: source ops-agent/lab.env"""

from __future__ import annotations

import sys
from pathlib import Path

CANDIDATES = [
    Path(__file__).resolve().parents[3] / "ops-agent" / "src",
    Path.cwd() / "src",
    Path.cwd().parent / "ops-agent" / "src",
]
for candidate in CANDIDATES:
    if (candidate / "ops_agent" / "safety.py").is_file():
        sys.path.insert(0, str(candidate))
        break

from ops_agent.safety import context_note, lab_problems  # noqa: E402


def main() -> int:
    problems = lab_problems()
    note = context_note()
    if problems:
        print("lab check failed:")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print("lab check passed")
    print(note)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
