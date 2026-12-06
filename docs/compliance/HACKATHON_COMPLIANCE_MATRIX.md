# Hackathon Compliance Matrix — Kaya AI Grand Challenge (Edition 2)

- **Event:** The Dawn of Superintelligence — Kaya AI Grand Challenge, Edition 2
- **Track:** Track 02 — Contextual Intelligence (Awareness)
- **Division:** Student
- **Round 1 Deadline:** December 6, 2026, 11:45 PM IST
- **Official Sources:**
  - https://kaya-ai-grand-challenge.devpost.com/
  - https://kaya-ai-grand-challenge.devpost.com/resources
  - https://kaya-ai-grand-challenge.devpost.com/rules
  - https://usekaya.ai/

> **Note:** Mandatory requirements below are derived strictly from the official Devpost overview, rules, and resources. Optional or recommended practices are explicitly labeled as **Recommended (Optional)** and are never misrepresented as mandatory.

## 1. Mandatory Submission Requirements

| # | Official Requirement | Classification | ARGUS Feature / Artifact | Implementation Location | Verification Method | Phase 0 Status |
|---|---|---|---|---|---|---|
| 1 | Explicit Track 02 (Contextual Intelligence), Student Division, and specific site-awareness problem identification | Mandatory | Project positioning & problem framing | `PROJECT_CONTEXT.md`, `README.md` | Document inspection | Implemented |
| 2 | Working prototype & runnable public/accessible code repository with setup/run instructions | Mandatory | Modular monolith (FastAPI + React + MCP) with reproducible setup | `backend/`, `apps/web/`, `README.md`, `Makefile` | Clean install, backend/frontend startup, test suite | Implemented (Phase 0 foundation) |
| 3 | Clear documentation of data sources (public, permitted, or self-prepared synthetic data) | Mandatory | Project APEX synthetic dataset provenance & labeling | `data/sample_projects/project_apex/README.md`, `docs/research/CONSTRUCTION_DOMAIN_CONTEXT.md` | Schema & fixture inspection | Implemented (minimal Phase 0 fixture) |
| 4 | Technical details: models used, approximate execution costs, and response times per run | Mandatory | Runtime metadata tracking in `ModelProvider`, `GeminiVisionExtractor` & `PerceptionResult` | `backend/argus/perception/gemini_vision.py`, `backend/argus/schemas/inspection.py` | Unit tests, live `gemini-2.5-flash` image extraction (`3769.86 ms`, `$0.000306`/image), & `evaluate_perception.py` | Implemented & Verified |
| 5 | Team profile: 2–4 members with names and college affiliations | Mandatory (Submission) | Team roster placeholder in README / Devpost submission | `README.md` (Team section) | Manual check before Devpost submission | Planned (to be finalized at submission) |
| 6 | 8–10 slide presentation deck summarizing product, problem space, architecture, and user persona | Mandatory (Submission) | Pitch deck (external deliverable) | Planned under `docs/submission/` in later phase | Manual review against 8–10 slide limit | Planned (Phase 2/Submission) |
| 7 | Demo video (up to 5 minutes) showing an end-to-end realistic job-site scenario | Mandatory (Submission) | End-to-end walkthrough video (external deliverable) | Planned in later phase after Phase 1 workflows | Manual playback & duration check (<= 5 min) | Planned (Phase 2/Submission) |

## 2. Official Judging Criteria Alignment

| Criterion | Weight | Official Focus | ARGUS Architectural Response | Phase 0 Status |
|---|---|---|---|---|
| **Accuracy** | 40% | Precise input handling, instruction following, zero hallucination/calculation errors | Neuro-symbolic verification: Gemini/OCR/QR for structured extraction, deterministic Python (`entity_resolution`, `specification_verifier`, `document_authority`, `spatial_verifier`, `delivery_verifier`) for comparisons & unit checks | Implemented & Verified (29/29 backend tests, 10/10 QR, 6/6 nameplate E2E) |
| **Customer Value** | 30% | Genuine high-stakes construction/procurement problem, clear user, immediate actionable output | Pre-installation verification for site engineers/PMs; discrepancy explanation + NetworkX schedule dependency exposure + counterfactual relocation + next action | Implemented & Verified (7 E2E acceptance cases + frontend workflow) |
| **Trustworthiness** | 20% | Handling ambiguous/missing inputs, abstaining or asking humans rather than guessing | `NEEDS_MORE_EVIDENCE` & `HUMAN_REVIEW_REQUIRED` gates, finding-level `EvidenceReference`, uncalibrated heuristic confidence, `installation_approved=False` | Implemented & Verified (zero forced matches, conflict/missing gates tested) |
| **Build Quality** | 10% | Reliable runnable repo, integration capability (MCP server for Amber), clear docs | Modular monolith, FastAPI + SQLite + React/Vite, 20-tool stdio MCP server (`start_investigation`, `resume_investigation`, etc.) + independent MCP client test, Docker config (daemon unavailable locally) | Implemented & Verified (32 pytest, ruff, 2 vitest, tsc, vite build) |

## 3. Recommended (Optional) Ecosystem Guidance

| Item | Classification | ARGUS Implementation | Status |
|---|---|---|---|
| Implement an MCP server so Amber can discover and invoke the agent | Recommended (Optional) | `backend/argus/mcp/server.py` using official `mcp` Python SDK + `get_project_context` tool | Implemented & tested via independent MCP client |
| Attend Kaya office hours for problem framing & Amber integration | Recommended (Optional) | Organizer outreach pending for Amber API/sandbox docs | In progress (external dependency) |
