# ARM64 image for AgentCore Runtime.
# The Strands deploy guide and the AgentCore container contract use linux/arm64.
# The deprecated starter-toolkit Dockerfile template also exposes 8000 and 9000
# and runs `python -m <module>`. This file exposes 8080, which that guide uses
# for the HTTP server, and documents the other ports in a comment.
# This image is not built by CI.
#
# https://strandsagents.com/docs/user-guide/sdk/deploy/deploy_to_bedrock_agentcore/python/
# https://github.com/aws/bedrock-agentcore-starter-toolkit/blob/main/src/bedrock_agentcore_starter_toolkit/utils/runtime/templates/Dockerfile.j2

FROM --platform=linux/arm64 public.ecr.aws/docker/library/python:3.12-slim

WORKDIR /app

# The BedrockAgentCoreApp import was not executed in this repo.
# Install it in the image you build, not in the laptop lab venv.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY entrypoint.py .

# 8080 is the port in the Strands container example.
# The starter-toolkit template also EXPOSEs 8000 and 9000.
EXPOSE 8080

# Non-root, matching the starter-toolkit template's intent.
RUN useradd --create-home --uid 1000 bedrock
USER bedrock

CMD ["python", "entrypoint.py"]
