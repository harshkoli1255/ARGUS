# Deployment Options — ARGUS (`v1.0.0-rc.1`)

> **Important:** Options B and C below are **proposed deployment architectures**, not currently live public deployments. Only Option A (local Docker Compose) has been executed and verified.

## Option A: Local Docker Compose Demonstration (Verified)
- **Command:** `docker compose up --build -d` (`http://localhost:3000` Web UI, `http://localhost:8000` FastAPI + Tesseract `5.5.0` + OpenCV).
- **Persistence:** Named volume `argus_runtime` mounted at `/app/runtime` stores SQLite WAL DB and EXIF-stripped evidence images across container restarts.
- **Cost:** `\$0` hosting; optional `GEMINI_API_KEY` injected at runtime.

## Option B: Access-Restricted Single-VM / Container Host (Proposed)
- Deploy `docker-compose.yml` on a private VM (e.g., Cloud Run / Fly.io / EC2 behind VPN or Identity-Aware Proxy / Basic Auth reverse proxy).
- **Requirements:** Python 3.12 + `tesseract-ocr` system package, persistent disk for `/app/runtime`, `ARGUS_CORS_ORIGINS` locked to the hosted origin, and secret-manager injection for `GEMINI_API_KEY`.
- **Warning:** Never expose unauthenticated `POST` mutation endpoints or MCP interfaces to the public internet.

## Option C: Split Static Frontend + Containerized Backend (Proposed)
- Host `apps/web/dist` behind an authenticated CDN/Nginx and run `backend/Dockerfile` on a container service with `ARGUS_CORS_ORIGINS` configured and `VITE_API_BASE_URL` set at build time. Ordinary static-only hosts cannot run the Python/Tesseract/SQLite backend.
