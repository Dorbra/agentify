"""The schema is the contract, with or without a model."""

from __future__ import annotations

import json

from pydantic import BaseModel, Field


class CiSummary(BaseModel):
    """A structured reading of one repository's recent CI."""

    repo: str = Field(description="owner/name")
    failing: bool = Field(description="True if the newest completed run failed")
    summary: str = Field(description="One sentence")


def main() -> None:
    print(json.dumps(CiSummary.model_json_schema(), indent=2))


if __name__ == "__main__":
    main()
