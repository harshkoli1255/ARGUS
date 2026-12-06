# ARGUS Development Roadmap

## Phase 0 — Foundation & Verifiable Skeleton (Current)
**Acceptance Criteria:**
- Repository structure, `PROJECT_CONTEXT.md`, `AGENTS.md`, compliance matrix, and architecture docs.
- Core Pydantic schemas (`domain.py`, `inspection.py`) and SQLite persistence (`projects`, `inspections`, `audit_events`).
- `ProjectContextProvider` + `LocalProjectContextProvider` + Project APEX minimal synthetic fixture.
- Genuine `get_project_context` service and MCP server (`mcp` SDK) verified by an independent MCP client.
- Configurable `GeminiModelProvider` (`google-genai` SDK) with usage/latency/cost tracking and honest credential status reporting.
- FastAPI health/readiness/context endpoints + minimal React/Vite/Tailwind frontend showing live backend status.
- Passing pytest, vitest/tsc/build, and MCP integration tests + `PHASE_0_IMPLEMENTATION_REPORT.md`.

## Phase 1 — Core Intelligence & Full Project APEX Dataset (Next)
1. Expand Project APEX synthetic dataset (multi-floor data center: chillers, switchgear, UPS, CRAH, drawings, POs, delivery receipts, schedule DAG) + separate held-out evaluation set.
2. Implement Perception layer (`perception/`): image metadata stripping, Gemini multimodal nameplate/equipment extraction, QR/barcode decoding, PDF spec extraction (PyMuPDF).
3. Implement Matching & Spatial layer (`matching/`, `spatial/`): RapidFuzz entity resolution, location marker & floor-plan grounding.
4. Implement Reasoning & Evidence layer (`reasoning/`, `evidence/`): deterministic attribute/unit/revision comparison, NetworkX schedule impact analysis, citation validator, heuristic confidence calculator.
5. Implement Adaptive Workflow state machine (`workflows/`) + remaining 5 MCP tools (`start_inspection`, `provide_additional_evidence`, `get_inspection_status`, `get_evidence`, `analyze_schedule_impact`).
6. Run 3-baseline evaluation (LLM-only vs. LLM+RAG vs. full ARGUS) and record measured metrics.

## Phase 2 — Industrial UI, Polish & Hackathon Submission
1. Build full Industrial Command Center UI (Command Center, New Inspection, Evidence Explorer, Site Map, Human Review Queue, Evaluation Lab).
2. Integrate Amber API if organizer sandbox access is granted (via `AmberProjectContextProvider`).
3. Record <= 5-minute demo video and finalize 8–10 slide pitch deck before December 6, 2026, 11:45 PM IST.
