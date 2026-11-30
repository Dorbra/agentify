"""Send OpenTelemetry spans to a local Phoenix server.

Importing this module does nothing. Call setup_tracing() only when you have
started Phoenix and you mean to record spans on this machine.
"""

from __future__ import annotations


def setup_tracing(project_name: str = "ops-agent"):
    try:
        from phoenix.otel import register
    except ImportError as exc:
        raise SystemExit(
            "Tracing packages are not installed. From ops-agent/: "
            "uv sync --extra tracing"
        ) from exc
    return register(project_name=project_name, auto_instrument=True)
