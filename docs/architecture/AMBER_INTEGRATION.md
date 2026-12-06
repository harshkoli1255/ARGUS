# Amber Integration Architecture

## 1. Relationship Between Amber and ARGUS
- **Amber (Kaya AI):** Upstream procurement, supply-chain orchestration, and conversational project knowledge worker.
- **ARGUS:** Downstream specialized **Contextual Intelligence** agent focused on physical site verification, nameplate/location grounding, and pre-installation discrepancy detection.
- **Positioning:** *"Amber knows what should be happening. ARGUS understands what is actually happening."*

## 2. Current Integration Boundary (Phase 0)
Because official Kaya AI / Amber API endpoints and sandbox credentials are pending organizer response, **no proprietary Kaya endpoints or SDKs are assumed or mocked as live**.

Instead, ARGUS implements two clean boundaries:
1. **`ProjectContextProvider` (`backend/argus/providers/base.py`):**
   - Abstract interface for fetching projects, equipment assets, POs, specs, documents, deliveries, locations, and schedule activities.
   - Current implementation: `LocalProjectContextProvider` (reads local Project APEX fixtures).
   - Future implementation: `AmberProjectContextProvider` (to be built once authorized Amber API docs are provided).
2. **Model Context Protocol (MCP) Server (`backend/argus/mcp/server.py`):**
   - Built on the official `mcp` Python SDK (`stdio` transport).
   - Exposes structured tools that Amber (or any MCP-compliant orchestrator) can discover and invoke.

## 3. MCP Tool Contracts

| Tool Name | Phase 0 Status | Purpose |
|---|---|---|
| `get_project_context` | **Implemented & Tested** | Retrieve structured project records (project, assets, POs, specs, locations, schedule, documents) by `project_id` and optional `asset_tag` / `location_code`. |
| `start_inspection` | Planned (Phase 1) | Start a new pre-installation equipment inspection from observation payloads. |
| `provide_additional_evidence` | Planned (Phase 1) | Resume a paused `NEEDS_MORE_EVIDENCE` inspection with new photos/markers/text. |
| `get_inspection_status` | Planned (Phase 1) | Poll or inspect current state, findings, and pending evidence requests. |
| `get_evidence` | Planned (Phase 1) | Resolve an `EvidenceReference` ID to its provenance, excerpt, and hash. |
| `analyze_schedule_impact` | Planned (Phase 1) | Compute downstream affected `ScheduleActivity` nodes from recorded dependencies. |

## 4. Honest Labeling of Demonstrations
Any end-to-end orchestration demo run via `scripts/mcp_client_demo.py` or `tests/integration/test_mcp_integration.py` is explicitly labeled as an **independent MCP integration test client** simulating how an orchestrator like Amber would call ARGUS—never as live Kaya AI production integration.
