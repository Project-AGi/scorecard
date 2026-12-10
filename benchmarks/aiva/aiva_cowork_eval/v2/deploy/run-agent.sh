#!/usr/bin/env bash
# Run any deployed model-harness against live SmolLM2 (llama.cpp).
# Usage: ./run-agent.sh <model-dir> --once "prompt..."
# Example: ./run-agent.sh agents-a1-apex-128k-t00 --once "what do I owe?"
set -Eeuo pipefail

HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
MODEL_DIR="$1"; shift
NAME="smol-agent-llama"
AGI_ROOT="${AGI_ROOT:-$HOME/AGi}"
MODEL_HOST_PATH="$AGI_ROOT/models/SmolLM2-135M-Instruct-Q4_K_M.gguf"
PORT="${SMOL_PORT:-8080}"

if [ ! -d "$HERE/$MODEL_DIR" ]; then
  echo "error: no such harness: $HERE/$MODEL_DIR" >&2
  echo "available:"; ls "$HERE" | grep 128k
  exit 1
fi
if [ ! -e "$MODEL_HOST_PATH" ]; then
  echo "error: weights not found at $MODEL_HOST_PATH" >&2
  exit 1
fi

if ! docker ps --format '{{.Names}}' | grep -qx "$NAME"; then
  echo "[smol] starting llama-server ($NAME) ..."
  docker rm -f "$NAME" >/dev/null 2>&1 || true
  docker run -d --name "$NAME" --gpus all \
    -p "127.0.0.1:${PORT}:8080" \
    -v "$AGI_ROOT/models:/models:ro" \
    ghcr.io/ggml-org/llama.cpp:server-cuda \
    -m /models/SmolLM2-135M-Instruct-Q4_K_M.gguf \
    --alias smol --host 0.0.0.0 --port 8080 \
    --ctx-size 4096 -ngl 99 >/dev/null
fi

for i in $(seq 1 60); do
  if curl -sf "http://127.0.0.1:${PORT}/health" >/dev/null 2>&1; then
    break
  fi
  sleep 2
  if [ "$i" = 60 ]; then echo "error: server never healthy" >&2; exit 1; fi
done

SMOL_BASE_URL="http://127.0.0.1:${PORT}" SMOL_MODEL="smol" \
  "$AGI_ROOT/AIVA/.venv/bin/python" "$HERE/$MODEL_DIR/agent.py" "$@"
