# Judge Quick Start Guide — ARGUS

Evaluate **ARGUS** in under 5 minutes without needing private API keys.

## 1. Execution Modes Explained
1. **Local Perception Mode (Default without `GEMINI_API_KEY`):** Uses `Tesseract 5.5.0` OCR, `OpenCV` QR decoding, Construction Evidence Graph, and deterministic contextual reasoning. Full workflow, abstention, discrepancy detection, and MCP tools run with zero external API calls.
2. **Full Hybrid Mode (Optional `GEMINI_API_KEY` in `.env`):** Adds `gemini-2.5-flash` multimodal vision alongside local OCR/QR and evidence fusion.
3. **Degraded Fallback Mode:** If `GEMINI_API_KEY` is configured but upstream Gemini returns `503` or times out, ARGUS automatically falls back to local OCR/QR + deterministic verification without crashing.

---

## 2. Option A: Docker Compose (Recommended)
```bash
# Start backend (:8000) and web UI (:3000)
docker compose up --build -d

# Check backend readiness
curl -sS http://127.0.0.1:8000/ready | python3 -m json.tool
```
Open **`http://127.0.0.1:3000`** in your browser.
*(To stop later without deleting persisted SQLite/evidence volumes: `docker compose down`.)*

---

## 3. Option B: Native Setup (Fallback)
**Prerequisites:** Python `>=3.12`, `uv`, Node.js `>=20`, `tesseract` (`brew install tesseract` on macOS).
```bash
# Install backend + frontend dependencies
make install

# Terminal 1: Backend (http://127.0.0.1:8000)
make backend

# Terminal 2: Frontend (http://127.0.0.1:5173)
make frontend
```

---

## 4. One-Command Local & Resume Demonstrations
```bash
# Runs real image-to-decision discrepancy check + pause/resume adaptive agent demo
make demo
```

## 5. Test the 20-Tool MCP Server
```bash
make mcp-demo
```

## 6. Run Tests & Reproducible Benchmarks
```bash
# Full backend pytest (39 tests incl. MCP) + frontend vitest + build
make test

# Phase 6.1 partition & generalization benchmarks
cd backend && .venv/bin/python ../scripts/run_phase6_1_benchmark.py
```
