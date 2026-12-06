"""Adaptive deterministic tool planner with optional validated model proposal guard."""

from argus.schemas.inspection import EntityMatchStatus, InspectionIntent, InspectionStatus
from argus.workflows.tool_registry import AgentToolRegistry


def select_policy_reason(
    intent: InspectionIntent,
    entity_status: EntityMatchStatus | None,
    has_location: bool,
    has_confirmed_mismatch: bool,
    degraded_mode: bool,
) -> list[str]:
    """Produce explicit, inspectable decision-policy reasons for selected tool steps."""
    reasons: list[str] = []
    if degraded_mode:
        reasons.append("Gemini unavailable/unconfigured; executing local OCR + QR degraded policy.")
    if entity_status == EntityMatchStatus.EXACT_MATCH:
        reasons.append("Clear asset identity resolved; skipped fuzzy fallback and retrieved focused context.")
    elif entity_status == EntityMatchStatus.CONFLICTING_IDENTIFIERS:
        reasons.append("Conflicting identifiers detected; halted equipment-specific clearance and escalated.")
    elif entity_status in (EntityMatchStatus.AMBIGUOUS_MATCH, EntityMatchStatus.NO_MATCH):
        reasons.append("Unresolved/ambiguous identity; prioritized distinguishing evidence request.")

    if intent == InspectionIntent.DELIVERY_RECEIVING:
        reasons.append("DELIVERY_RECEIVING intent; prioritized PO/delivery reconciliation over install-zone mismatch.")
    elif not has_location:
        reasons.append("Missing location marker; ran non-spatial checks and requested zone QR evidence.")

    if has_confirmed_mismatch:
        reasons.append("Confirmed discrepancy detected; triggered schedule dependency impact and resolution planner.")
    return reasons


def validate_model_proposed_tool(
    proposed_tool: str,
    registry: AgentToolRegistry,
    remaining_budget: int,
) -> tuple[bool, str]:
    """Validate an optional LLM-proposed tool call against allowlist and budget."""
    if remaining_budget <= 0:
        return False, "Execution budget exhausted; rejecting proposed tool."
    if not registry.is_registered(proposed_tool):
        return False, f"Proposed tool '{proposed_tool}' is not in allowlisted registry; falling back to deterministic policy."
    spec = registry.get_spec(proposed_tool)
    if spec.side_effect == "state_write" and proposed_tool not in ("analyze_observation", "persist_inspection_and_review"):
        return False, f"Unapproved state_write tool '{proposed_tool}' rejected."
    return True, "Valid allowlisted tool proposal."


def rank_evidence_requests_reason(status: InspectionStatus, candidate_count: int) -> str:
    """Return transparent heuristic ranking rationale for evidence acquisition."""
    if status == InspectionStatus.HUMAN_REVIEW_REQUIRED:
        return "Ranked conflict-resolution evidence highest to resolve contradictory authoritative identifiers."
    if candidate_count > 1:
        return f"Requested serial-number evidence because {candidate_count} candidate assets share matching attributes."
    return "Requested missing critical field (identity or zone QR) required by inspection scope."
