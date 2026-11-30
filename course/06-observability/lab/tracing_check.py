"""Confirm the Phoenix client is installed without opening an exporter."""

from __future__ import annotations


def main() -> None:
    from phoenix.otel import register

    if not callable(register):
        raise SystemExit("phoenix.otel.register is missing")
    print("phoenix.otel.register is importable")
    print("tracing stays off until OPS_AGENT_TRACING=phoenix")


if __name__ == "__main__":
    main()
