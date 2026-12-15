# Backend image (FastAPI + AI pipeline). Built from the repository root: docker compose build backend
# Linux is required: fcntl (single-process lock), resource limits in the parser sandbox and the locked Linux wheels.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MALLOC_ARENA_MAX=2 \
    HF_HOME=/app/hf-cache

# Tesseract for OCR of scanned pages and images; nothing else from the system is needed at runtime
RUN apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Locked dependencies first (cached layer); torch's CPU wheel comes from the PyTorch index
COPY requirements.lock.txt .
RUN pip install --no-cache-dir uv \
    && uv pip install --system --no-cache -r requirements.lock.txt \
        --index-url https://pypi.org/simple \
        --extra-index-url https://download.pytorch.org/whl/cpu \
        --index-strategy unsafe-best-match

COPY ai ./ai
COPY backend ./backend

# Unprivileged user; the data and model-cache directories are mounted as volumes
RUN useradd --create-home --uid 1000 app \
    && mkdir -p /app/data/backend /app/hf-cache \
    && chown -R app:app /app/data /app/hf-cache
USER app

EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=5s --start-period=30s --retries=12 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=4)"

# Bring the schema up to date (creates the database on first start), then serve with one process
CMD ["sh", "-c", "python -m backend.app.db.migrate && exec uvicorn --factory backend.app.main:create_app --no-proxy-headers --host 0.0.0.0 --port 8000"]
