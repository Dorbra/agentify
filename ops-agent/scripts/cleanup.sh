#!/usr/bin/env bash
# Remove generated lab files inside ops-agent/.
# Prints the cluster, container, and model commands. Does not run them
# unless you pass the matching flag.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

rm -rf .chroma .langgraph_api .pytest_cache checkpoints.sqlite
find . -type d -name __pycache__ -prune -exec rm -rf {} +
echo "Removed local index, checkpoints, and caches under $ROOT"

cat <<'EOF'

These commands are yours to run. This script did not run them:

  kind delete cluster --name agent-lab --kubeconfig "$KUBECONFIG"
  docker rm -f phoenix
  docker compose down
  # optional, if you used Colima only for this lab:
  # colima delete

Revoke the personal GitHub token in GitHub settings when you are finished.
EOF

if [[ "${1:-}" == "--models" ]]; then
  if command -v ollama >/dev/null 2>&1; then
    ollama rm qwen3:14b qwen3:8b qwen3:4b qwen3:1.7b nomic-embed-text || true
  else
    echo "ollama is not on PATH"
  fi
fi
