#!/usr/bin/env bash
set -euo pipefail

API_HOST="${API_HOST:-127.0.0.1}"
API_PORT="${API_PORT:-8000}"
UI_PORT="${PORT:-7860}"
PYTHON_BIN="${PYTHON_BIN:-python3}"

export BACKEND_API_URL="http://${API_HOST}:${API_PORT}"
export CORS_ALLOWED_ORIGINS="http://localhost:${UI_PORT},http://127.0.0.1:${UI_PORT}"

echo "[startup] Launching FastAPI backend on ${API_HOST}:${API_PORT}..."
"${PYTHON_BIN}" -m uvicorn backend.app.main:app \
    --host "${API_HOST}" \
    --port "${API_PORT}" \
    --log-level info &
BACKEND_PID=$!

cleanup() {
    echo "[shutdown] Stopping FastAPI backend (PID=${BACKEND_PID})..."
    kill "${BACKEND_PID}" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "[startup] Waiting for FastAPI /health readiness..."
READY=0
for _ in $(seq 1 30); do
    if curl -fsS "http://${API_HOST}:${API_PORT}/health" 2>/dev/null | grep -q '"model_available":true'; then
        READY=1
        break
    fi
    sleep 1
done

if [ "${READY}" -ne 1 ]; then
    echo "[startup] ERROR: FastAPI backend failed readiness check." >&2
    exit 1
fi
echo "[startup] FastAPI backend is healthy. Launching Streamlit UI on 0.0.0.0:${UI_PORT}..."

exec "${PYTHON_BIN}" -m streamlit run frontend/streamlit_app/app.py \
    --server.address 0.0.0.0 \
    --server.port "${UI_PORT}" \
    --server.headless true \
    --browser.gatherUsageStats false
