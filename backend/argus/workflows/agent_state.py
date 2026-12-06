"""Typed agent state machine, valid transitions, budgets, and execution traces."""

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field

from argus.schemas.inspection import (
    EntityMatch,
    EvidenceRequest,
    InspectionIntent,
    InspectionResult,
)


class AgentRunState(StrEnum):
    """Explicit agent execution states (distinct from InspectionStatus verdict)."""

    CREATED = "CREATED"
    VALIDATING_INPUT = "VALIDATING_INPUT"
    ANALYZING_OBSERVATION = "ANALYZING_OBSERVATION"
    RETRIEVING_CONTEXT = "RETRIEVING_CONTEXT"
    RESOLVING_IDENTITY = "RESOLVING_IDENTITY"
    VERIFYING_REQUIREMENTS = "VERIFYING_REQUIREMENTS"
    ANALYZING_IMPACT = "ANALYZING_IMPACT"
    AWAITING_EVIDENCE = "AWAITING_EVIDENCE"
    AWAITING_HUMAN_REVIEW = "AWAITING_HUMAN_REVIEW"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


VALID_AGENT_TRANSITIONS: dict[AgentRunState, set[AgentRunState]] = {
    AgentRunState.CREATED: {
        AgentRunState.VALIDATING_INPUT,
        AgentRunState.CANCELLED,
        AgentRunState.FAILED,
    },
    AgentRunState.VALIDATING_INPUT: {
        AgentRunState.ANALYZING_OBSERVATION,
        AgentRunState.RETRIEVING_CONTEXT,
        AgentRunState.AWAITING_HUMAN_REVIEW,
        AgentRunState.FAILED,
        AgentRunState.CANCELLED,
    },
    AgentRunState.ANALYZING_OBSERVATION: {
        AgentRunState.RETRIEVING_CONTEXT,
        AgentRunState.AWAITING_EVIDENCE,
        AgentRunState.AWAITING_HUMAN_REVIEW,
        AgentRunState.FAILED,
        AgentRunState.CANCELLED,
    },
    AgentRunState.RETRIEVING_CONTEXT: {
        AgentRunState.RESOLVING_IDENTITY,
        AgentRunState.AWAITING_HUMAN_REVIEW,
        AgentRunState.FAILED,
        AgentRunState.CANCELLED,
    },
    AgentRunState.RESOLVING_IDENTITY: {
        AgentRunState.VERIFYING_REQUIREMENTS,
        AgentRunState.AWAITING_EVIDENCE,
        AgentRunState.AWAITING_HUMAN_REVIEW,
        AgentRunState.FAILED,
        AgentRunState.CANCELLED,
    },
    AgentRunState.VERIFYING_REQUIREMENTS: {
        AgentRunState.ANALYZING_IMPACT,
        AgentRunState.AWAITING_EVIDENCE,
        AgentRunState.AWAITING_HUMAN_REVIEW,
        AgentRunState.COMPLETED,
        AgentRunState.FAILED,
        AgentRunState.CANCELLED,
    },
    AgentRunState.ANALYZING_IMPACT: {
        AgentRunState.AWAITING_EVIDENCE,
        AgentRunState.AWAITING_HUMAN_REVIEW,
        AgentRunState.COMPLETED,
        AgentRunState.FAILED,
        AgentRunState.CANCELLED,
    },
    AgentRunState.AWAITING_EVIDENCE: {
        AgentRunState.ANALYZING_OBSERVATION,
        AgentRunState.RETRIEVING_CONTEXT,
        AgentRunState.AWAITING_HUMAN_REVIEW,
        AgentRunState.CANCELLED,
        AgentRunState.FAILED,
    },
    AgentRunState.AWAITING_HUMAN_REVIEW: {
        AgentRunState.ANALYZING_OBSERVATION,
        AgentRunState.RETRIEVING_CONTEXT,
        AgentRunState.COMPLETED,
        AgentRunState.CANCELLED,
    },
    AgentRunState.COMPLETED: {
        AgentRunState.ANALYZING_OBSERVATION,
        AgentRunState.RETRIEVING_CONTEXT,
    },
    AgentRunState.FAILED: set(),
    AgentRunState.CANCELLED: set(),
}


class InvalidStateTransitionError(ValueError):
    """Raised when an invalid agent state transition is attempted."""


def assert_valid_transition(from_state: AgentRunState, to_state: AgentRunState) -> None:
    """Validate an agent state transition against VALID_AGENT_TRANSITIONS."""
    if from_state == to_state:
        return
    allowed = VALID_AGENT_TRANSITIONS.get(from_state, set())
    if to_state not in allowed:
        raise InvalidStateTransitionError(
            f"Invalid agent state transition: {from_state.value} -> {to_state.value}"
        )


class ExecutionBudget(BaseModel):
    """Configurable execution guardrails preventing runaway agent loops."""

    max_tool_calls: int = Field(default=20, ge=1, le=50)
    max_evidence_cycles: int = Field(default=2, ge=1, le=10)
    tool_timeout_seconds: float = Field(default=15.0, gt=0.0)
    max_total_seconds: float = Field(default=60.0, gt=0.0)
    max_tokens: int = Field(default=50_000, ge=0)
    max_cost_usd: float = Field(default=0.25, ge=0.0)


class BudgetConsumption(BaseModel):
    """Observed resource usage for an agent run."""

    tool_calls: int = 0
    evidence_cycles: int = 0
    elapsed_ms: float = 0.0
    total_tokens: int = 0
    estimated_cost_usd: float = 0.0
    cache_hits: int = 0


class ToolExecutionTraceEntry(BaseModel):
    """Observable execution trace record for a single tool invocation."""

    step_id: str
    run_id: str
    tool_name: str
    started_at: datetime
    ended_at: datetime
    duration_ms: float
    input_summary: dict[str, Any] = Field(default_factory=dict)
    output_summary: dict[str, Any] = Field(default_factory=dict)
    status: str
    evidence_ids: list[str] = Field(default_factory=list)
    from_state: AgentRunState
    to_state: AgentRunState
    policy_reason: str
    error_details: str | None = None
    model_tokens: int = 0
    estimated_cost_usd: float = 0.0


class RecommendedActionItem(BaseModel):
    """Grounded, prioritized advisory action produced by the resolution planner."""

    action_id: str
    description: str
    related_findings: list[str] = Field(default_factory=list)
    priority: int = Field(ge=1)
    prerequisite_actions: list[str] = Field(default_factory=list)
    required_evidence: list[str] = Field(default_factory=list)
    suggested_role: str
    human_approval_required: bool = True
    potentially_resolved_findings: list[str] = Field(default_factory=list)
    remaining_uncertainty: str = ""


class AgentRunRecord(BaseModel):
    """Persistent, resumable state of an ARGUS adaptive investigation."""

    schema_version: str = "1.0.0"
    run_id: str
    project_id: str
    inspection_id: str | None = None
    intent: InspectionIntent = InspectionIntent.INSTALLATION_CHECK
    objective: str = "Pre-installation contextual verification"
    state: AgentRunState = AgentRunState.CREATED
    observation_ids: list[str] = Field(default_factory=list)
    known_facts: dict[str, Any] = Field(default_factory=dict)
    unresolved_facts: list[str] = Field(default_factory=list)
    candidate_assets: list[EntityMatch] = Field(default_factory=list)
    tool_history: list[ToolExecutionTraceEntry] = Field(default_factory=list)
    pending_evidence_requests: list[EvidenceRequest] = Field(default_factory=list)
    budget: ExecutionBudget = Field(default_factory=ExecutionBudget)
    budget_used: BudgetConsumption = Field(default_factory=BudgetConsumption)
    result_versions: list[int] = Field(default_factory=list)
    inspection_result: InspectionResult | None = None
    recommended_actions: list[RecommendedActionItem] = Field(default_factory=list)
    execution_fingerprint: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    failure_details: str | None = None
