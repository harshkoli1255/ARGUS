"""Deterministic counterfactual assessment over hypothetical inspection copies."""

from argus.evidence.graph import ConstructionEvidenceGraph
from argus.reasoning.decision_engine import run_contextual_reasoning
from argus.schemas.domain import ProjectContextBundle
from argus.schemas.inspection import (
    CounterfactualResult,
    InspectionIntent,
    InspectionResult,
    PerceptionResult,
)


def evaluate_counterfactual(
    current_result: InspectionResult,
    bundle: ProjectContextBundle,
    graph: ConstructionEvidenceGraph,
    observations: list[PerceptionResult],
    proposed_location_marker: str | None = None,
    proposed_asset_tag: str | None = None,
) -> CounterfactualResult:
    """Simulate a hypothetical corrective action without mutating project or inspection state."""
    hypothetical_obs = [o.model_copy(deep=True) for o in observations]
    assumptions: list[str] = []

    if proposed_location_marker:
        assumptions.append(f"Assumes equipment is physically relocated to '{proposed_location_marker}'.")
        for obs in hypothetical_obs:
            for attr in obs.fused_attributes:
                if attr.name == "location_marker":
                    attr.raw_value = proposed_location_marker
                    attr.normalized_value = proposed_location_marker
                    attr.conflict_reason = None
    if proposed_asset_tag:
        assumptions.append(f"Assumes equipment identity is verified as '{proposed_asset_tag}'.")

    if not assumptions:
        assumptions.append("No hypothetical changes supplied; re-evaluated current inputs.")

    sim_result = run_contextual_reasoning(
        inspection_id=f"{current_result.inspection_id}-SIM",
        bundle=bundle,
        graph=graph,
        observations=hypothetical_obs,
        intent=current_result.intent or InspectionIntent.INSTALLATION_CHECK,
        asset_tag_hint=proposed_asset_tag,
        user_location_marker=proposed_location_marker,
    )

    before_ids = {f.finding_id for f in current_result.findings}
    after_ids = {f.finding_id for f in sim_result.findings}
    resolved = sorted(before_ids - after_ids)
    remaining = sorted(after_ids)

    return CounterfactualResult(
        proposed_action="; ".join(assumptions),
        assumptions=assumptions,
        potentially_resolved_findings=resolved,
        remaining_unresolved_findings=remaining,
        potentially_affected_dependencies=sim_result.potentially_affected_activities,
        required_human_verification=(
            "Physical relocation/re-inspection and human supervisor sign-off required; "
            "simulation does not grant engineering clearance."
        ),
        limitations=[
            "Hypothetical simulation only; no actual project records or schedule states were modified."
        ],
    )
