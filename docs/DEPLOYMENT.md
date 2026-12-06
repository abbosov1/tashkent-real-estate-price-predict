# Deployment & Production Guide

## 1. Hosting Provider Audit (Verified December 2026)

Before selecting a deployment architecture, current free-tier terms and hardware limits were verified:

| Provider | Free-Tier Availability (2026) | Resources | Key Limitations |
|---|---|---|---|
| **Streamlit Community Cloud** | **Available ($0)** for unlimited public GitHub apps | ~2 shared vCPU, ~690 MB – 2.7 GB RAM | Single exposed web port; apps sleep after **12 hours** of zero visitor traffic (woken on click). |
| **Hugging Face Spaces (Docker)** | CPU Basic hardware is **$0/hr** (`2 vCPU, 16 GB RAM, 50 GB ephemeral disk`), though creating new Docker compute Spaces on some free personal accounts may require a **PRO ($9/mo)** account; sleeps after **48 hours** of inactivity | `2 vCPU, 16 GB RAM` | Non-persistent container filesystem; requires external authorization (`HF_TOKEN` / browser login) to push. |
| **Local / Self-Hosted Docker** | **100% Free & Immediately Verifiable** | Host CPU/RAM | Runs the exact FastAPI (`127.0.0.1:8000`) + Streamlit (`0.0.0.0:7860`) container stack cleanly. |

---

## 2. Production Architecture

```text
Browser User  ──►  Streamlit UI (0.0.0.0:7860 / :8501)
                         │
                         │ HTTP JSON (BACKEND_API_URL=http://127.0.0.1:8000)
                         ▼
                   FastAPI Backend (backend.app.main:app)
                         │
                         │ SHA-256 Verified Deserialization at Startup
                         ▼
                   artifacts/models/champion_model_v1.0.0.joblib
                   artifacts/models/uncertainty_calibrator_v1.0.0.joblib
```

---

## 3. Environment Variables (`.env.example`)

| Variable | Default | Purpose |
|---|---|---|
| `APP_ENV` | `production` | Disables debug stack traces |
| `LOG_LEVEL` | `INFO` | Structured backend log verbosity |
| `API_HOST` | `127.0.0.1` | FastAPI bind address |
| `API_PORT` | `8000` | FastAPI port |
| `PORT` | `7860` | Streamlit exposed HTTP port |
| `BACKEND_API_URL` | `http://127.0.0.1:8000` | URL queried by Streamlit `RealEstateAPIClient` |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:8501,http://127.0.0.1:8501` | Explicit allowlisted origins (never `*`) |
| `MODEL_ARTIFACT_DIR` | `artifacts` | Directory containing `metadata/model_metadata.json` |

---

## 4. Local Production-Like Startup

### Option A: Single-Command Production Script
```bash
chmod +x scripts/start_production.sh
PYTHON_BIN=.venv/bin/python PORT=8501 ./scripts/start_production.sh
```
This script launches `uvicorn` on `127.0.0.1:8000`, polls `GET /health` until `"model_available": true`, and starts headless `streamlit` on `0.0.0.0:8501`.

### Option B: Docker Container Build & Run
```bash
docker build -t tashkent-re-predictor:1.0.0 .
docker run --rm -p 7860:7860 tashkent-re-predictor:1.0.0
```
Then open `http://localhost:7860`.

---

## 5. Cloud Deployment Instructions (Authorization Boundary)

Deploying publicly to **Hugging Face Spaces** or **Streamlit Community Cloud** requires interactive account authentication (`huggingface-cli login` or GitHub OAuth on `share.streamlit.io`). Per security rules, no credentials are invented or stored in this repository:
1. Push this Git repository to your GitHub account (`.gitignore` excludes `.venv/`, `.env`, and caches while keeping versioned `artifacts/` available).
2. **For Docker-based hosting (HF Spaces / Render / Railway)**: Select **Docker** runtime; `Dockerfile` exposes port `7860`, runs as non-root `uid=1000`, and executes `scripts/start_production.sh` with built-in `HEALTHCHECK`.
3. **For two-service cloud deployment**: Deploy `uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT` as the backend service, and set `BACKEND_API_URL` in your Streamlit Community Cloud app secrets to point to the live HTTPS backend URL.
