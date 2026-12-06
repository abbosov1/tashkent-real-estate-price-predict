FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_ENV=production \
    OMP_NUM_THREADS=2 \
    API_HOST=127.0.0.1 \
    API_PORT=8000 \
    BACKEND_API_URL=http://127.0.0.1:8000 \
    PORT=7860

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 appuser
WORKDIR /app

COPY requirements.txt pyproject.toml README.md ./
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

COPY src ./src
COPY backend ./backend
COPY frontend ./frontend
COPY artifacts ./artifacts
COPY data/external ./data/external
COPY data/reports ./data/reports
COPY scripts/start_production.sh ./scripts/start_production.sh

RUN pip install --no-cache-dir --no-deps -e . && \
    chmod +x /app/scripts/start_production.sh && \
    chown -R appuser:appuser /app

USER appuser

EXPOSE 7860

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8000/health && curl -fsS http://127.0.0.1:${PORT:-7860}/_stcore/health || exit 1

CMD ["/app/scripts/start_production.sh"]
