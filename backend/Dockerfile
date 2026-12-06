FROM python:3.12-slim

WORKDIR /app/backend

RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir uv

COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev

COPY backend/argus ./argus
COPY data /app/data
RUN mkdir -p /app/runtime/evidence

ENV ARGUS_PROJECT_DATA_DIR=/app/data/sample_projects
ENV ARGUS_DATABASE_URL=sqlite:////app/runtime/argus.db
ENV ARGUS_EVIDENCE_STORAGE_DIR=/app/runtime/evidence

EXPOSE 8000

CMD ["sh", "-c", ".venv/bin/uvicorn argus.api.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
