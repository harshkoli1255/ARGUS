# MCP Integration Guide — ARGUS

> *"ARGUS implements and tests a standard MCP interface intended for Amber integration. Direct integration with the proprietary Amber environment has not yet been verified."*

## 1. Server Entry Point & Transport
- **Module:** `argus.mcp.server` (`backend/argus/mcp/server.py`)
- **Transport:** `stdio` (official `mcp` Python SDK; stdout reserved strictly for JSON-RPC frames)
- **Startup Command:**
  ```bash
  cd backend
  ARGUS_PROJECT_DATA_DIR=../data/sample_projects .venv/bin/python -m argus.mcp.server
  ```
- **Environment Variables:** `ARGUS_PROJECT_DATA_DIR`, `ARGUS_DATABASE_URL`, `ARGUS_EVIDENCE_STORAGE_DIR`, optional `GEMINI_API_KEY`.

## 2. Registered MCP Tools (20 Total)
### High-Level Investigation Tools (Recommended Entry Points)
1. `start_investigation(project_id, intent, objective, observation_ids, image_paths, location_marker, asset_tag_hint)` — Launches a bounded, persistent `AgentRunRecord` state machine.
2. `resume_investigation(project_id, run_id, observation_ids, image_paths, location_marker, asset_tag_hint)` — Submits additional evidence and resumes a paused `AWAITING_EVIDENCE` / `AWAITING_HUMAN_REVIEW` run.
3. `get_investigation_status(project_id, run_id)` — Returns current `AgentRunState`, `pending_evidence_requests`, `inspection_result`, and `recommended_actions`.
4. `get_investigation_trace(project_id, run_id)` — Returns chronological `ToolExecutionTraceEntry` steps and budget consumption.
5. `get_asset_history(project_id, asset_id)` — Returns past observations, inspections, and contextual memory for an asset.

### Context, Perception & Verification Tools
- `get_project_context`, `get_equipment_context`, `get_location_context`, `get_document_revision_history`, `get_evidence`, `get_schedule_dependencies`
- `analyze_physical_observation`, `get_observation_status`, `provide_additional_observation`, `get_observation_evidence`
- `verify_installation`, `get_inspection_status`, `provide_inspection_evidence`, `analyze_schedule_impact`, `evaluate_counterfactual`

## 3. Security, Budgets & Verification
- Every tool argument is Pydantic-validated and project-scoped; path traversal and arbitrary file reads are rejected.
- `ExecutionBudget` bounds tool calls, evidence cycles, tokens, and elapsed time.
- Verified via independent `stdio` MCP client in `tests/integration/test_mcp_integration.py` and runnable via `make mcp-demo`.
