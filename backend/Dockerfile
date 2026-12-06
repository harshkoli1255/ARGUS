FROM python:3.12-slim

WORKDIR /app/backend

RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir uv

COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev

COPY backend/argus ./argus
COPY data /app/data

ENV ARGUS_PROJECT_DATA_DIR=/app/data/sample_projects/project_apex
ENV ARGUS_DATABASE_URL=sqlite:////app/data/argus.db

EXPOSE 8000

CMD [".venv/bin/uvicorn", "argus.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
