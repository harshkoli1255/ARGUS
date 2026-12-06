"""Grounded, prioritized advisory resolution-action planner."""

from argus.schemas.inspection import InspectionResult, InspectionStatus
from argus.workflows.agent_state import RecommendedActionItem


def plan_resolution_actions(result: InspectionResult) -> list[RecommendedActionItem]:
    """Produce ordered advisory actions from structured findings without mutating records."""
    actions: list[RecommendedActionItem] = []
    priority = 1

    # Always prioritize identity conflicts/ambiguities before equipment-specific actions
    identity_findings = [f for f in result.findings if f.category == "identity"] + [
        f for f in result.unresolved_findings if f.category == "identity"
    ]
    if identity_findings:
        actions.append(
            RecommendedActionItem(
                action_id=f"ACT-PLAN-{priority:02d}",
                description="Resolve equipment identity before proceeding with installation or procurement sign-off.",
                related_findings=[f.finding_id for f in identity_findings],
                priority=priority,
                required_evidence=["Clear nameplate photograph", "Asset QR tag"],
                suggested_role="Site Engineer",
                human_approval_required=True,
                potentially_resolved_findings=[f.finding_id for f in identity_findings],
                remaining_uncertainty="Equipment identity is currently unresolved or conflicting.",
            )
        )
        priority += 1

    # Technical specification / revision discrepancies
    spec_findings = [f for f in result.findings if f.category in ("specification", "revision")]
    if spec_findings:
        actions.append(
            RecommendedActionItem(
                action_id=f"ACT-PLAN-{priority:02d}",
                description="Hold installation and escalate technical specification/revision discrepancy for qualified engineering review.",
                related_findings=[f.finding_id for f in spec_findings],
                priority=priority,
                prerequisite_actions=[a.action_id for a in actions],
                required_evidence=["Approved IFC specification", "Vendor submittal"],
                suggested_role="Project Supervisor",
                human_approval_required=True,
                potentially_resolved_findings=[f.finding_id for f in spec_findings],
                remaining_uncertainty="Engineering disposition required; ARGUS cannot approve spec deviations.",
            )
        )
        priority += 1

    # Location discrepancies
    loc_findings = [f for f in result.findings if f.category == "location"]
    if loc_findings:
        actions.append(
            RecommendedActionItem(
                action_id=f"ACT-PLAN-{priority:02d}",
                description="Verify physical zone QR marker and coordinate relocation to planned installation zone if confirmed misplaced.",
                related_findings=[f.finding_id for f in loc_findings],
                priority=priority,
                prerequisite_actions=[a.action_id for a in actions[:1]] if identity_findings else [],
                required_evidence=["Zone QR marker photo alongside asset"],
                suggested_role="Site Engineer",
                human_approval_required=True,
                potentially_resolved_findings=[f.finding_id for f in loc_findings],
            )
        )
        priority += 1

    # Delivery / quantity discrepancies
    del_findings = [f for f in result.findings if f.category == "quality"]
    if del_findings:
        actions.append(
            RecommendedActionItem(
                action_id=f"ACT-PLAN-{priority:02d}",
                description="Reconcile physical delivery count against purchase order and gate receipt.",
                related_findings=[f.finding_id for f in del_findings],
                priority=priority,
                required_evidence=["Signed packing slip", "Physical unit count"],
                suggested_role="Procurement Coordinator",
                human_approval_required=True,
                potentially_resolved_findings=[f.finding_id for f in del_findings],
            )
        )
        priority += 1

    if not actions and result.status == InspectionStatus.VERIFIED_AGAINST_RECORDS:
        actions.append(
            RecommendedActionItem(
                action_id="ACT-PLAN-01",
                description="Records match available observations; route to qualified supervisor for final pre-installation sign-off.",
                related_findings=[],
                priority=1,
                suggested_role="Project Supervisor",
                human_approval_required=True,
                remaining_uncertainty="Record match only; physical safety/engineering inspection remains required.",
            )
        )

    return actions
