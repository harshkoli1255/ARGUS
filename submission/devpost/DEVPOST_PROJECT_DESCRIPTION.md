# ARGUS — The Missing Eyes of Construction Intelligence

## Inspiration
Construction teams rely on digital records—purchase orders, engineering specifications, IFC drawings, delivery logs, and CPM schedules—to manage complex builds. Yet on site, a piece of equipment can have a completely valid nameplate while sitting on the wrong floor, carrying the wrong voltage rating, or violating an incomplete schedule prerequisite. Amber knows what *should* be happening; we built **ARGUS (Adaptive Reasoning and Grounded Understanding System)** so construction intelligence understands what is *actually* happening on site.

## What it does
ARGUS is an evidence-grounded multimodal contextual intelligence agent for site engineers, procurement leads, and supervisors:
- **Ingests & Sanitizes Physical Evidence:** Accepts equipment photos, QR markers, and field notes, validating magic bytes/pixel limits and stripping EXIF/GPS metadata.
- **Extracts & Fuses Facts:** Combines `gemini-2.5-flash` vision with local `Tesseract 5.5.0` OCR and `OpenCV` QR decoding, corroborating or flagging conflicts across modalities.
- **Verifies Against Project Context:** Queries a `NetworkX` Construction Evidence Graph (`ProjectContextProvider` boundary) to run deterministic unit-aware spec checks, zero-circular-reasoning entity resolution, IFC-vs-draft document authority checks, multi-shipment delivery reconciliation, and CPM schedule impact analysis.
- **Refuses to Guess:** Pauses in `AWAITING_EVIDENCE` when critical fields (e.g., `model_number`, `location_marker`, `quantity`) are missing, and resumes the exact same `RUN-ID` once supplemental evidence arrives. Always sets `installation_approved = false` with explicit human-review escalation.

## How we built it
- **Frontend:** React 19, TypeScript, Vite, Tailwind CSS v4, Framer Motion, React Router 7 (12 responsive routes).
- **Backend & Persistence:** FastAPI modular monolith (`backend/argus/`), Pydantic v2 schemas, SQLAlchemy + SQLite WAL, NetworkX, RapidFuzz.
- **Perception:** `google-genai` (`gemini-2.5-flash`), `pytesseract` (`Tesseract 5.5.0`), `OpenCV` QR detector.
- **Agent & Integration:** 12-state `AgentRunState` orchestrator, `ExecutionBudget`, Contextual Memory, Human Review Queue, and a 20-tool `stdio` MCP server (`argus.mcp.server`).
- **Deployment:** Docker Compose (`argus-backend` + `argus-web` Nginx with `argus_runtime` persistent volume).

## Challenges we ran into
- **Diagnostic Fixture Integrity:** Our original 22-case synthetic evaluation partition (`eval_scenarios.json`) scored `4/22` because its generator used nonexistent `APEX-SPLIT-*` tags and omitted `observed_attributes`—teaching us to audit fixtures rigorously while preserving historical scores.
- **Preventing Hallucinated Verifications:** Tuning abstention gates across `INSTALLATION_CHECK`, `DELIVERY_RECEIVING`, `STORAGE_CHECK`, and `GENERAL_OBSERVATION` so missing evidence abstains without over-blocking valid checks.
- **Provider & Deployment Resilience:** Handling upstream Gemini HTTP `503` errors via automatic local OCR/QR fallback, plus resolving Docker project-path scoping, Nginx SPA routing, and mobile `375px` layout overflow.

## Accomplishments that we're proud of
- **Zero False Verifications:** `0/14` on corrected diagnostic Partition C2 (`22/22` exact match, `16/16` semantically supported findings), `0/2` on developer generalization regression (`6/6` exact match), and `15/15` on Phase 7.2 live image-based scenarios (`240–456 ms` local OCR/QR mode).
- **Resilience Over Raw Wrappers:** In a 6-image controlled comparison, Gemini-only hit `2/6` `503` errors and `2/6` false verifications (including a blurred nameplate), whereas Full ARGUS achieved `0/6` errors and `0/6` false verifications.
- **End-to-End Verification:** `39/39` backend/MCP tests, `152/152` SHA-256 evidence registry checks, `2/2` Playwright desktop/mobile E2E tests, and 20-tool `stdio` MCP client verification.

## What we learned
Combining multimodal LLM vision with deterministic neuro-symbolic verification, explicit document revision authority, and mandatory abstention turns fragile AI demos into inspectable, trustworthy engineering tools.

## What's next for ARGUS
- Authorized `ProjectContextProvider` integration with Kaya AI's Amber environment (currently awaiting organizer access).
- Blind team-authored holdout and field smartphone evaluation (`scripts/score_holdout.py` ready).
- Multi-tenant OAuth/RBAC and calibrated empirical confidence scoring for pilot site deployments.

## Built with
`python`, `fastapi`, `pydantic`, `sqlite`, `networkx`, `gemini-2.5-flash`, `tesseract-ocr`, `opencv`, `react`, `typescript`, `tailwindcss`, `vite`, `playwright`, `docker`, `mcp`
