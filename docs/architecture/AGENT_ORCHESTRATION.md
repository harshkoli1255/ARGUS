# Agent Orchestration Architecture — ARGUS Phase 4

- **State Machine (`backend/argus/workflows/agent_state.py`):** 12 explicit `AgentRunState` values with validated transition table (`VALID_AGENT_TRANSITIONS`). Agent execution state is strictly separated from `InspectionStatus`.
- **Execution Budgets:** Configurable `ExecutionBudget` (`max_tool_calls=20`, `max_evidence_cycles=2`, `tool_timeout_seconds=15.0`, `max_total_seconds=60.0`, `max_tokens=50000`, `max_cost_usd=0.25`) + execution fingerprinting to avoid redundant re-runs.
- **Persistent Resumption:** `InvestigationService` persists `AgentRunRecord` in SQLite `agent_runs` so paused `AWAITING_EVIDENCE` runs survive restarts and resume cleanly under the same `run_id` and `inspection_id`.
