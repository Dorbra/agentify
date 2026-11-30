# Plain Python image for the read-only agent.
# The model is NOT in this image. Point OLLAMA_BASE_URL at Ollama on the host
# (http://host.docker.internal:11434 from Docker Desktop or Colima).
#
# `langgraph dockerfile` writes a different image based on langchain/langgraph-api
# (Agent Server). This file is the local lab image and does not use that base.
FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml README.md langgraph.json ./
COPY src ./src
COPY runbooks ./runbooks

RUN pip install --no-cache-dir .

ENV OPS_AGENT_EMBEDDINGS=hash \
    OLLAMA_BASE_URL=http://host.docker.internal:11434 \
    OLLAMA_MODEL=qwen3:8b \
    PYTHONDONTWRITEBYTECODE=1

CMD ["python", "-m", "ops_agent.agent"]
