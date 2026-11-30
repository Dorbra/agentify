"""Locations inside the ops-agent project."""

from __future__ import annotations

import os
from pathlib import Path

# src/ops_agent/paths.py -> parents[2] == ops-agent/ in an editable install.
PROJECT_ROOT = Path(__file__).resolve().parents[2]


def runbooks_dir() -> Path:
    override = os.getenv("OPS_AGENT_RUNBOOKS")
    if override:
        return Path(override).expanduser().resolve()
    return PROJECT_ROOT / "runbooks"
