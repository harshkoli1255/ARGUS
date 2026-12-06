# Agent Tool Contracts (`backend/argus/workflows/tool_registry.py`)

Every internal tool is allowlisted in `AgentToolRegistry` with explicit `ToolSpec` metadata (`purpose`, `preconditions`, `expected_output`, `timeout_seconds`, `side_effect`, `project_scoped=True`). Optional LLM-proposed tools are validated by `validate_model_proposed_tool` before execution.
