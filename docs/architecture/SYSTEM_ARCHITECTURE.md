# System Architecture — ARGUS

## 1. Architectural Style
ARGUS is built as a **modular monolith** in Python (FastAPI) paired with a TypeScript/React frontend (`apps/web`) and an MCP server (`argus.mcp`) sharing the exact same application services and repositories.

Why a modular monolith:
- Zero distributed-systems overhead during rapid hackathon iteration.
- Single source of truth for business logic across HTTP REST endpoints and MCP tools.
- Easy local execution (`uv` + `npm`) and containerized deployment (`docker-compose.yml`).

## 2. Six-Layer Intelligence Architecture

```
+-------------------------------------------------------------------+
|                   Interfaces (Shared Services)                    |
|   FastAPI HTTP API (/api/v1/*)     |    MCP Server (stdio / SDK)  |
+-------------------------------------------------------------------+
                                 |
                                 v
+-------------------------------------------------------------------+
|                  F. Adaptive Agent Intelligence                   |
|  Bounded State Machine | Missing-Evidence Loop | Pause & Resume   |
+-------------------------------------------------------------------+
       |                         |                         |
       v                         v                         v
+---------------+      +------------------+      +------------------+
| A. Perception |      | B. Contextual    |      | C. Spatial       |
| - Gemini VLM  |      | - ContextProvider|      | - Markers/Plans  |
| - OCR/QR/Meta |      | - Entity Resolve |      | - Planned vs Obs |
+---------------+      +------------------+      +------------------+
       \                         |                         /
        \                        v                        /
         +--------->  D. Reasoning Intelligence  <-------+
                      - Deterministic Comparisons
                      - Unit & ID Normalization
                      - Revision & Schedule Impact
                                 |
                                 v
+-------------------------------------------------------------------+
|              E. Evidence & Trust Intelligence                     |
|  Citation Validation | Heuristic Confidence | Audit Trail (SQLite)|
+-------------------------------------------------------------------+
```

## 3. Provider & Integration Boundaries
- **Context Provider (`ProjectContextProvider`):** Abstract interface decoupling ARGUS core intelligence from where project records live.
  - Phase 0: `LocalProjectContextProvider` reading structured JSON fixtures (`data/sample_projects/project_apex/`).
  - Future: `AmberProjectContextProvider` once official Kaya AI / Amber API documentation is received.
- **Model Provider (`ModelProvider`):** Abstract interface decoupling reasoning/perception from the underlying LLM SDK.
  - Phase 0: `GeminiModelProvider` wrapping the official `google-genai` SDK with runtime model selection via env vars, bounded retries, timeouts, and token/latency/cost tracking.

## 4. Persistence Layer (Phase 0)
- **SQLite** via **SQLAlchemy 2.x** (`backend/argus/models/` and `backend/argus/repositories/`).
- Stores `projects`, `inspections`, and `audit_events` so workflow state and audit trails persist across restarts.
- Database initialization is idempotent and runs cleanly on startup or via CLI/test fixtures.

## 5. Phase 0 Scope vs. Phase 1+
- **Phase 0 (Implemented):** Core schemas, SQLite persistence, `LocalProjectContextProvider`, Project APEX minimal fixture, `ProjectContextService`, MCP server (`get_project_context`) + independent MCP client test, configurable `GeminiModelProvider`, FastAPI health/readiness/context endpoints, and minimal React frontend showing live backend status.
- **Phase 1+ (Planned):** Multimodal perception pipeline (image/nameplate/QR/PDF), entity matching (RapidFuzz), NetworkX construction evidence graph, deterministic verification engine, inspection state machine, and full Command Center UI.
