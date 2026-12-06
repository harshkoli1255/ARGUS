# Deployment Guide — ARGUS (`v1.0.0-rc.1`)

## 1. Local Docker Deployment (Verified & Currently Running)
- **Start:** `docker compose up --build -d`
- **Web UI:** `http://localhost:3000` (Nginx with SPA fallback)
- **Backend API & Readiness:** `http://localhost:8000/ready` (`projects_loaded=2`, `tesseract` + `opencv_qr` active, `20` MCP tools)
- **Persistence:** Named volume `argus_runtime:/app/runtime` stores SQLite WAL DB and EXIF-stripped evidence.

## 2. Hackathon Submission Rules & Public Hosting
- A reproducible GitHub repository with `docker-compose.yml`, `README.md`, and `docs/JUDGE_QUICKSTART.md` allows judges to run ARGUS locally without personal API credentials.
- Do **not** submit `http://localhost:3000` as a public hosted URL, and do **not** expose unauthenticated mutation endpoints (`POST /observations`, `POST /agent-runs`) or MCP servers to the public internet without VPN/IAP/auth proxy protection (see `docs/DEPLOYMENT_OPTIONS.md`).
