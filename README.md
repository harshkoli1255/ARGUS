<div align="center">
  <img src="apps/web/public/argus-logo.svg" alt="ARGUS Logo" width="72" height="72" />
  <h1>ARGUS — Adaptive Reasoning and Grounded Understanding System</h1>
  <p><strong>The Dawn of Superintelligence — Kaya AI Grand Challenge (Edition 2)</strong><br/>
  Track 02: Contextual Intelligence · Student Division</p>
  <p><em>"Amber knows what should be happening. ARGUS understands what is actually happening."</em></p>
</div>

---

## 1. Problem Statement & Product Vision
Construction sites suffer from a persistent gap between **digital project records** (engineering specifications, IFC drawing revisions, purchase orders, delivery receipts, and CPM schedule dependencies) and **physical site reality** (equipment nameplates, QR zone markers, and staged hardware). Installing wrong-model, unapproved-revision, or out-of-sequence equipment causes costly rework and schedule delays.

**ARGUS** is an evidence-grounded multimodal contextual intelligence agent that connects physical construction observations to digital project records, detects discrepancies before installation, explains downstream schedule exposure, and escalates ambiguous or conflicting evidence to qualified humans.

> **Important Scope Statement:** ARGUS provides records-based verification (`VERIFIED_AGAINST_RECORDS`) and advisory recommendations (`installation_approved` is always `false`). It is not an engineering, structural, electrical, or safety sign-off and does not replace qualified construction professionals.

---

## 2. Genuine Application Screenshots
| Command Center (Desktop) | ARGUS Investigator (Location Mismatch & Schedule) |
|---|---|
| ![Command Center](docs/screenshots/final-release/command-center.png) | ![Investigator Result](docs/screenshots/final-release/location-mismatch-result.png) |

| Site Intelligence (Interactive Zone Map) | Evaluation Benchmarks | Mobile Investigator (`390×844`) |
|---|---|---|
| ![Site Intelligence](docs/screenshots/final-release/site-map.png) | ![Evaluation Benchmarks](docs/screenshots/final-release/benchmarks.png) | ![Mobile Investigator](docs/screenshots/final-release/mobile-investigator.png) |

All 21 Concept C release screenshots are stored in `docs/screenshots/final-release/`.

---

## 3. Primary Workflow & Key Innovations
`Physical Observation (Photo / QR / Note)` → `Multimodal Perception & EXIF Stripping` → `Evidence Fusion` → `Entity Resolution` → `Construction Evidence Graph & Spec/Spatial/Delivery/Schedule Reasoning` → `Grounded Findings + Citations + Adaptive Evidence Request / Human Review`

- **Zero-Circular-Reasoning Entity Resolution:** Resolves equipment via tag, serial, and model numbers (RapidFuzz + exact normalization) without ever using expected installation location to force identity.
- **Neuro-Symbolic Verification & Mandatory Abstention:** Separates observed physical facts from authoritative digital records; refuses to verify when critical attributes (e.g., `model_number` under `INSTALLATION_CHECK`, `quantity` under `DELIVERY_RECEIVING`) are missing.
- **Resilient Hybrid Fallback:** Combines `gemini-2.5-flash` vision with local `Tesseract 5.5.0` OCR + `OpenCV` QR decoding; automatically degrades to local deterministic verification if upstream Gemini API calls fail (`503` / rate limit / missing key).
- **Resumable Adaptive Agent & 20-Tool MCP Server:** Persists investigation state (`AgentRunRecord`) in SQLite and exposes 20 standardized tools over `stdio` MCP (`argus.mcp.server`).

---

## 4. Architecture Overview
```mermaid
flowchart LR
  UI["React + TypeScript UI (12 Routes)"] --> API["FastAPI HTTP (/api/v1)"]
  MCPClient["External MCP Client (Amber / Judge)"] --> MCP["ARGUS MCP Server (20 Tools, stdio)"]
  API --> Services["Shared Services (Observation, Context, Inspection, Investigation, Review)"]
  MCP --> Services
  Services --> Perception["Perception: Gemini 2.5 Flash + Tesseract OCR + OpenCV QR + Fusion"]
  Services --> Graph["NetworkX Construction Evidence Graph"]
  Services --> Engine["Deterministic Reasoning Engine & Trust Gates"]
  Services --> DB["SQLite WAL + EXIF-Stripped Evidence Storage"]
  Services --> Provider["ProjectContextProvider (Local JSON Fixture / Future Amber Adapter)"]
```
Detailed Mermaid diagrams for all 7 subsystems are in [docs/architecture/SYSTEM_DIAGRAMS.md](docs/architecture/SYSTEM_DIAGRAMS.md).

---

## 5. Technology Stack
- **Backend:** Python 3.12 (`uv`), FastAPI, Pydantic v2, SQLAlchemy + SQLite (WAL), NetworkX, RapidFuzz, OpenCV, `pytesseract` (`tesseract 5.5.0`), `google-genai` (`gemini-2.5-flash`), `mcp`.
- **Frontend:** React 19, TypeScript 5.7, Vite 6, Tailwind CSS v4, Framer Motion, React Router 7, Vitest, Playwright.
- **Deployment:** Docker Compose (`argus-backend` Python 3.12-slim + Tesseract + `argus-web` Nginx).

---

## 6. Quick-Start Installation
See [docs/JUDGE_QUICKSTART.md](docs/JUDGE_QUICKSTART.md) for the complete judge evaluation walkthrough.

### Option A: Docker Compose (Recommended, No API Key Required for Local Mode)
```bash
docker compose up --build -d
```
- **Web UI:** `http://127.0.0.1:3000`
- **Backend Readiness:** `http://127.0.0.1:8000/ready`
- *(Optional)* Pass `GEMINI_API_KEY` at runtime in `.env` (never baked into images) to enable live `gemini-2.5-flash` vision alongside local OCR/QR.

### Option B: Native Local Setup & One-Command Demo
```bash
# 1. Install dependencies
make install

# 2. Run one-command local discrepancy + adaptive resume demos (no Gemini key required)
make demo

# 3. Start backend (:8000) and frontend (:5173) in separate terminals
make backend
make frontend
```

---

## 7. First-Investigation Walkthrough
1. Open `http://127.0.0.1:3000/investigate` (or `:5173/investigate`).
2. Select `PROJECT-APEX` and intent `INSTALLATION_CHECK`.
3. Attach fixture `obs_01_nameplate.png` (or upload a photo) and enter location marker `LOC-F3-UPS` (wrong bay for `APEX-CH-401`, which is planned for `LOC-F4-PR-B`).
4. Click **Start Investigation** — inspect the `Mismatch Detected` verdict, `FND-LOCATION_MISMATCH`, grounded `EvidenceReference` citations, downstream schedule exposure (`ACT-APEX-032`, `ACT-ELEC-CH401`), and recommended action.

---

## 8. MCP Integration
ARGUS implements and tests a standard MCP `stdio` server (`argus.mcp.server`) with **20 registered tools** including `start_investigation`, `resume_investigation`, `get_investigation_status`, `get_investigation_trace`, and `get_asset_history`.
> *"ARGUS implements and tests a standard MCP interface intended for Amber integration. Direct integration with the proprietary Amber environment has not yet been verified."*

See [docs/MCP_INTEGRATION_GUIDE.md](docs/MCP_INTEGRATION_GUIDE.md) and run `make mcp-demo`.

---

## 9. Evaluation Summary (No Target Inflation)
Full methodology and confusion matrices are in [docs/FINAL_EVALUATION_SUMMARY.md](docs/FINAL_EVALUATION_SUMMARY.md):

| Partition / Benchmark | `n` | Exact Match | False Verifications | Notes |
|---|---|---|---|---|
| **Partition A:** `dev_scenarios.json` | 30 | `18/30` (`60.0%`) | **`0/23`** (`0.0%`) | Original Phase 1 dev baseline (preserved) |
| **Partition B:** `dev_scenarios_v2_corrected.json` | 30 | `23/30` (`76.7%`) | **`0/23`** (`0.0%`) | Corrected dev diagnostics |
| **Partition C (Preserved):** `eval_scenarios.json` | 22 | `4/22` (`18.2%`) | **`0/17`** (`0.0%`) | Historical; used non-existent `APEX-SPLIT-*` tags & zero attrs |
| **Partition C2 (Diagnostic):** `eval_scenarios_v2_corrected.json` | 22 | **`22/22` (`100.0%`)** | **`0/14`** (`0.0%`) | Diagnostic fixed wiring; `0.919 ms` median reasoning |
| **Generalization Regression (Dev-Authored):** `generalization_regression_v6_1.json` | 6 | **`6/6` (`100.0%`)** | **`0/2`** (`0.0%`) | `PROJECT-MERIDIAN` multi-intent regression |
| **Comparative Image Subset (`n=6`):** Local / Full ARGUS vs Gemini-only | 6 | — | **`0/6` ARGUS vs `2/6` Gemini-only** | Gemini-only had `2/6` `503` errors & `2/6` false verifs; ARGUS `0/6` errors |
| **Partition D:** Independent Team Holdout | — | **Pending** | **Pending** | Blind harness (`scripts/score_holdout.py`) ready; awaiting team inputs |

---

## 10. Runtime Model, Cost & Dataset Provenance
- **Runtime Models:** `gemini-2.5-flash` (optional hybrid multimodal vision; paid-tier reference rates `\$0.30/1M` input, `\$2.50/1M` output) + local `Tesseract 5.5.0` OCR + `OpenCV` QR + deterministic reasoning (`\$0.00` external API fee in local mode; see [docs/MODEL_AND_COST_CARD.md](docs/MODEL_AND_COST_CARD.md)).
- **Synthetic Datasets:** Two fictional construction projects (`PROJECT-APEX`, `PROJECT-MERIDIAN`, 32 assets, 152 SHA-256-verified evidence registry entries; see [docs/DATASET_DOCUMENTATION.md](docs/DATASET_DOCUMENTATION.md)).

---

## 11. Security, Privacy & Known Limitations
- **Security & Privacy:** Magic-byte/MIME validation, decompression-bomb protection, automatic EXIF/GPS stripping, path-traversal guards, parameterized SQL, and zero `dangerouslySetInnerHTML` sinks ([SECURITY.md](file:///Users/harshkoli/ARGUS/SECURITY.md)).
- **Known Limitations:** Synthetic project data (no live construction pilot), pending independent blind holdout, pending authorized Kaya Amber access, and single-workspace local auth model ([docs/LIMITATIONS.md](docs/LIMITATIONS.md)).

---

## 12. Team Information
- **Team Members & Affiliations:** *[To be populated by team prior to Devpost submission]*
- **Hackathon:** The Dawn of Superintelligence — Kaya AI Grand Challenge, Edition 2 (Track 02 — Contextual Intelligence, Student Division)
