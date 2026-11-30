.PHONY: install test eval agent ingest studio lab-check clean-local

install:
	uv sync --extra dev --extra tracing

test:
	uv run pytest -q

eval:
	uv run pytest evals -q

agent:
	uv run python -m ops_agent.agent

ingest:
	uv run python -m ops_agent.rag.ingest

studio:
	uv run langgraph dev --host 127.0.0.1 --port 2024 --no-browser

lab-check:
	bash -lc 'source ./lab.env && uv run python ../course/00-setup-and-safety/lab/check_lab.py'

clean-local:
	rm -rf .chroma .langgraph_api .pytest_cache checkpoints.sqlite
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
