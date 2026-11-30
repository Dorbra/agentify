"""AgentCore entrypoint sketch for the ops agent.

Two current docs import the app class differently:

- starter toolkit quickstart: `from bedrock_agentcore import BedrockAgentCoreApp`
- Strands deploy guide: `from bedrock_agentcore.runtime import BedrockAgentCoreApp`

This file uses the first. It was not imported or run here. Confirm the
import against the package version you install before you build an image.

The AWS invoke example sends {"prompt": "..."}. Some callers nest it under
"input". This function accepts both.
"""

from __future__ import annotations

import os

from bedrock_agentcore import BedrockAgentCoreApp
from langchain_aws import ChatBedrockConverse

app = BedrockAgentCoreApp()


def _model():
    # One-line swap from ChatOllama. No credentials are read by importing
    # this module in the laptop lab, because this file is not on the test path.
    return ChatBedrockConverse(
        model_id=os.environ["OPS_AGENT_MODEL_ID"],
        region_name=os.environ.get("AWS_REGION", "us-east-1"),
    )


def _question(payload: dict) -> str:
    if isinstance(payload.get("prompt"), str):
        return payload["prompt"]
    nested = payload.get("input")
    if isinstance(nested, dict) and isinstance(nested.get("prompt"), str):
        return nested["prompt"]
    return ""


@app.entrypoint
def invoke(payload):
    if not isinstance(payload, dict):
        payload = {}
    question = _question(payload)
    # The full ops-agent graph stays in the repo. Wiring every tool into
    # this process is a later change. This sketch shows the model swap and
    # the entrypoint the runtime calls.
    model = _model()
    message = model.invoke(question or "Say that you are the read-only ops assistant.")
    text = message.content if isinstance(message.content, str) else str(message.content)
    return {"result": text}


if __name__ == "__main__":
    app.run()
