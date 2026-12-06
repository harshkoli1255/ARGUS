"""Typed internal tool registry wrapping shared ARGUS services."""

from collections.abc import Callable
from typing import Any, Literal

from pydantic import BaseModel


class ToolSpec(BaseModel):
    """Metadata and safety contract for an internal agent tool."""

    name: str
    purpose: str
    preconditions: list[str]
    expected_output: str
    timeout_seconds: float = 15.0
    side_effect: Literal["read_only", "state_write"] = "read_only"
    project_scoped: bool = True


class AgentToolRegistry:
    """Allowlisted registry of internal ARGUS capabilities."""

    def __init__(self) -> None:
        self._specs: dict[str, ToolSpec] = {}
        self._handlers: dict[str, Callable[..., Any]] = {}

    def register(self, spec: ToolSpec, handler: Callable[..., Any]) -> None:
        """Register a typed tool and its handler."""
        self._specs[spec.name] = spec
        self._handlers[spec.name] = handler

    def list_tools(self) -> list[ToolSpec]:
        """Return all registered tool contracts."""
        return list(self._specs.values())

    def is_registered(self, name: str) -> bool:
        """Return True if tool name is allowlisted."""
        return name in self._specs

    def get_spec(self, name: str) -> ToolSpec:
        """Return ToolSpec or raise KeyError."""
        return self._specs[name]

    def invoke(self, name: str, **kwargs: Any) -> Any:
        """Invoke an allowlisted tool handler."""
        if name not in self._handlers:
            raise KeyError(f"Tool '{name}' is not in the allowlisted registry.")
        return self._handlers[name](**kwargs)


def build_default_tool_specs() -> list[ToolSpec]:
    """Return canonical tool specifications for the Phase 4 agent."""
    return [
        ToolSpec(
            name="validate_inputs",
            purpose="Validate project existence and observation/image references.",
            preconditions=["project_id provided"],
            expected_output="Validated project context handle",
            side_effect="read_only",
        ),
        ToolSpec(
            name="analyze_observation",
            purpose="Run multimodal perception pipeline on raw site photographs.",
            preconditions=["raw image bytes provided"],
            expected_output="PerceptionResult with fused attributes and quality report",
            side_effect="state_write",
        ),
        ToolSpec(
            name="retrieve_project_context",
            purpose="Load project records and ConstructionEvidenceGraph.",
            preconditions=["valid project_id"],
            expected_output="ProjectContextBundle and evidence graph",
            side_effect="read_only",
        ),
        ToolSpec(
            name="resolve_equipment_identity",
            purpose="Resolve physical observations to candidate EquipmentAsset records.",
            preconditions=["observations loaded"],
            expected_output="EntityResolutionResult (EXACT/STRONG/AMBIGUOUS/CONFLICTING/NO_MATCH)",
            side_effect="read_only",
        ),
        ToolSpec(
            name="verify_contextual_requirements",
            purpose="Run document authority, spec, spatial, temporal, and delivery checks.",
            preconditions=["entity resolution completed"],
            expected_output="InspectionResult with grounded findings and trust gates",
            side_effect="read_only",
        ),
        ToolSpec(
            name="analyze_schedule_impact",
            purpose="Traverse downstream schedule DAG dependencies for confirmed discrepancies.",
            preconditions=["inspection findings available"],
            expected_output="ScheduleImpactResult",
            side_effect="read_only",
        ),
        ToolSpec(
            name="plan_resolution_actions",
            purpose="Generate prioritized advisory actions with role and approval gates.",
            preconditions=["inspection result available"],
            expected_output="Ordered list of RecommendedActionItem",
            side_effect="read_only",
        ),
        ToolSpec(
            name="persist_inspection_and_review",
            purpose="Persist InspectionResult and create human-review queue item if required.",
            preconditions=["inspection result validated"],
            expected_output="Persisted inspection ID and review item",
            side_effect="state_write",
        ),
    ]
