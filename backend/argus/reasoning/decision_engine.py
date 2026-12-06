"""Neuro-symbolic contextual decision engine and trust gates."""

import uuid

from argus.evidence.graph import ConstructionEvidenceGraph
from argus.reasoning.context_retrieval import retrieve_focused_context
from argus.reasoning.delivery_verifier import reconcile_delivery
from argus.reasoning.document_authority import resolve_document_authority
from argus.reasoning.entity_resolution import get_asset_by_id, resolve_entity
from argus.reasoning.schedule_impact import analyze_schedule_impact
from argus.reasoning.spatial_verifier import verify_spatial_context
from argus.reasoning.specification_verifier import verify_specifications
from argus.reasoning.temporal_verifier import verify_temporal_context
from argus.schemas.domain import ProjectContextBundle
from argus.schemas.inspection import (
    ConfidenceAssessment,
    EntityMatchStatus,
    EvidenceReference,
    EvidenceRequest,
    ExtractedAttribute,
    FindingType,
    InspectionFinding,
    InspectionIntent,
    InspectionResult,
    InspectionStatus,
    PerceptionResult,
    SpecCheckStatus,
    StructuredExplanation,
)


def _fallback_evidence(
    observations: list[PerceptionResult], bundle: ProjectContextBundle
) -> EvidenceReference:
    for obs in observations:
        if obs.evidence_references:
            return obs.evidence_references[0]
    return EvidenceReference(
        source_id=f"CTX-{bundle.project.project_id}",
        source_type="document",
        document_name=bundle.project.name,
        record_identifier=bundle.project.project_id,
        excerpt="Project context metadata",
        provenance="project_context_provider",
    )


def run_contextual_reasoning(
    inspection_id: str,
    bundle: ProjectContextBundle,
    graph: ConstructionEvidenceGraph,
    observations: list[PerceptionResult],
    intent: InspectionIntent = InspectionIntent.INSTALLATION_CHECK,
    asset_tag_hint: str | None = None,
    user_location_marker: str | None = None,
    result_version: int = 1,
) -> InspectionResult:
    """Execute deterministic contextual verification over validated observations."""
    obs_ids = [o.observation_id for o in observations]
    all_obs_attrs: list[ExtractedAttribute] = [
        a for o in observations for a in o.extracted_attributes
    ]
    all_ev_refs: list[EvidenceReference] = [
        r for o in observations for r in o.evidence_references
    ]
    fallback_ev = _fallback_evidence(observations, bundle)

    entity_res = resolve_entity(bundle, observations, asset_tag_hint=asset_tag_hint)
    asset = get_asset_by_id(bundle, entity_res.matched_asset_id)
    ctx = retrieve_focused_context(bundle, asset)
    doc_auth = resolve_document_authority(ctx.documents)
    all_ev_refs.extend(doc_auth.evidence_refs)

    spec_checks = verify_specifications(ctx, observations) if asset else []
    spatial_res = verify_spatial_context(
        bundle, ctx, observations, intent=intent, user_location_marker=user_location_marker
    )
    temporal_res = verify_temporal_context(observations)
    delivery_res = reconcile_delivery(ctx, observations)
    schedule_res = analyze_schedule_impact(graph, ctx)

    confirmed_findings: list[InspectionFinding] = []
    unresolved_findings: list[InspectionFinding] = []
    evidence_requests: list[EvidenceRequest] = []

    def add_req(field: str, prompt: str, reason: str, priority: str = "high") -> None:
        if any(r.missing_field == field for r in evidence_requests):
            return
        evidence_requests.append(
            EvidenceRequest(
                request_id=f"REQ-{uuid.uuid4().hex[:8].upper()}",
                missing_field=field,
                prompt_for_user=prompt,
                reason=reason,
                accepted_modalities=["image", "qr"],
                priority=priority,  # type: ignore[arg-type]
            )
        )

    # 1. Entity resolution findings
    if entity_res.status == EntityMatchStatus.CONFLICTING_IDENTIFIERS:
        confirmed_findings.append(
            InspectionFinding(
                finding_id=f"FND-{FindingType.CONFLICTING_IDENTIFIERS.value}",
                category="identity",
                severity="critical",
                summary=entity_res.explanation,
                evidence_refs=[fallback_ev],
                recommended_action="Stop work and visually verify asset nameplate and QR tag with supervisor.",
            )
        )
        add_req(
            "resolve_identity_conflict",
            "Photograph the physical nameplate and asset QR tag together to resolve identity conflict.",
            entity_res.explanation,
        )
    elif entity_res.status == EntityMatchStatus.AMBIGUOUS_MATCH:
        unresolved_findings.append(
            InspectionFinding(
                finding_id=f"FND-{FindingType.AMBIGUOUS_ASSET_IDENTITY.value}",
                category="identity",
                severity="warning",
                summary=entity_res.explanation,
                evidence_refs=[fallback_ev],
                recommended_action="Capture serial number close-up to disambiguate candidate assets.",
            )
        )
        add_req(
            "serial_number",
            "Capture a clear close-up of the equipment serial number to disambiguate candidates.",
            entity_res.explanation,
        )
    elif entity_res.status == EntityMatchStatus.NO_MATCH:
        unresolved_findings.append(
            InspectionFinding(
                finding_id=f"FND-{FindingType.ASSET_NOT_FOUND.value}",
                category="identity",
                severity="warning",
                summary=entity_res.explanation,
                evidence_refs=[fallback_ev],
                recommended_action="Verify whether this equipment belongs to another project or PO.",
            )
        )
        add_req(
            "asset_tag",
            "Capture the complete equipment nameplate including asset tag and serial number.",
            entity_res.explanation,
        )

    # 2. Document authority findings (scoped to documents relevant to asset category or general plans)
    electrical_cats = {"ups", "switchgear", "transformer", "distribution cabinet"}
    asset_is_elec = bool(asset and asset.category.lower() in electrical_cats)
    relevant_unapproved = [
        d.document_id
        for d in ctx.documents
        if d.revisions
        and not any(r.status.upper() in {"APPROVED", "ISSUED_FOR_CONSTRUCTION", "IFC"} for r in d.revisions)
        and (d.doc_type != "electrical_plan" or asset_is_elec)
    ]
    if doc_auth.conflicts or relevant_unapproved:
        summary_parts = list(doc_auth.conflicts)
        if relevant_unapproved:
            summary_parts.append(f"Relevant documents with no approved revision: {relevant_unapproved}")
        unresolved_findings.append(
            InspectionFinding(
                finding_id=f"FND-{FindingType.DOCUMENT_REVISION_CONFLICT.value}",
                category="revision",
                severity="warning",
                summary="; ".join(summary_parts),
                evidence_refs=doc_auth.evidence_refs or [fallback_ev],
                recommended_action="Confirm current Issued-for-Construction (IFC) document revision.",
            )
        )

    # 3. Specification checks
    for chk in spec_checks:
        ev_list = [e for e in (chk.observed_evidence, chk.expected_evidence) if e is not None] or [fallback_ev]
        if chk.status == SpecCheckStatus.MISMATCH:
            ftype = (
                FindingType.EQUIPMENT_MODEL_MISMATCH
                if chk.attribute == "model_number"
                else (
                    FindingType.EQUIPMENT_CATEGORY_MISMATCH
                    if chk.attribute == "category"
                    else FindingType.SPECIFICATION_MISMATCH
                )
            )
            confirmed_findings.append(
                InspectionFinding(
                    finding_id=f"FND-{ftype.value}-{chk.attribute}",
                    category="specification",
                    severity="critical",
                    summary=chk.explanation,
                    observed_value=chk.observed_value,
                    expected_value=chk.expected_value,
                    evidence_refs=ev_list,
                    recommended_action=f"Hold installation and escalate '{chk.attribute}' discrepancy to engineering.",
                )
            )
        elif chk.status == SpecCheckStatus.INCOMPARABLE:
            unresolved_findings.append(
                InspectionFinding(
                    finding_id=f"FND-{FindingType.UNIT_INCOMPATIBILITY.value}-{chk.attribute}",
                    category="specification",
                    severity="warning",
                    summary=chk.explanation,
                    observed_value=chk.observed_value,
                    expected_value=chk.expected_value,
                    evidence_refs=ev_list,
                    recommended_action="Clarify engineering rating units before accepting equipment.",
                )
            )
        elif chk.status == SpecCheckStatus.MISSING_OBSERVATION and chk.attribute in ("model_number", "voltage_v"):
            unresolved_findings.append(
                InspectionFinding(
                    finding_id=f"FND-{FindingType.REQUIRED_ATTRIBUTE_MISSING.value}-{chk.attribute}",
                    category="specification",
                    severity="warning",
                    summary=chk.explanation,
                    expected_value=chk.expected_value,
                    evidence_refs=ev_list,
                    recommended_action=f"Photograph nameplate section showing '{chk.attribute}'.",
                )
            )
            add_req(
                chk.attribute,
                f"Capture a close-up of the nameplate showing '{chk.attribute}'.",
                chk.explanation,
                priority="medium",
            )
        elif chk.status == SpecCheckStatus.MISSING_REQUIREMENT:
            unresolved_findings.append(
                InspectionFinding(
                    finding_id=f"FND-{FindingType.MISSING_PROJECT_CONTEXT.value}",
                    category="specification",
                    severity="warning",
                    summary=chk.explanation,
                    evidence_refs=[fallback_ev],
                    recommended_action="Upload or link approved equipment specification.",
                )
            )

    # 4. Spatial findings
    if spatial_res.status in ("MISMATCH", "CONFLICT"):
        confirmed_findings.append(
            InspectionFinding(
                finding_id=f"FND-{FindingType.LOCATION_MISMATCH.value}",
                category="location",
                severity="critical",
                summary=spatial_res.explanation,
                observed_value=spatial_res.observed_location_id,
                expected_value=spatial_res.planned_location_id,
                evidence_refs=[fallback_ev],
                recommended_action=(
                    f"Do not bolt/install here. Relocate asset to planned zone '{spatial_res.planned_location_id}'."
                ),
            )
        )
    elif spatial_res.status == "UNKNOWN":
        unresolved_findings.append(
            InspectionFinding(
                finding_id=f"FND-{FindingType.LOCATION_UNKNOWN.value}",
                category="location",
                severity="warning",
                summary=spatial_res.explanation,
                evidence_refs=[fallback_ev],
                recommended_action="Scan installation zone QR marker to verify physical placement.",
            )
        )
        add_req(
            "location_marker",
            "Scan or photograph the installation zone QR location marker.",
            spatial_res.explanation,
        )

    # 5. Delivery findings
    if delivery_res.status in ("MISMATCH", "CONFLICT"):
        confirmed_findings.append(
            InspectionFinding(
                finding_id=f"FND-{FindingType.DELIVERY_QUANTITY_MISMATCH.value}",
                category="quality",
                severity="warning",
                summary=delivery_res.explanation,
                observed_value=delivery_res.observed_quantity,
                expected_value=delivery_res.ordered_quantity,
                evidence_refs=[fallback_ev],
                recommended_action="Reconcile delivery manifest with procurement lead.",
            )
        )
    elif intent == InspectionIntent.DELIVERY_RECEIVING and delivery_res.status in ("ABSTAINED", "PARTIAL_DELIVERY"):
        unresolved_findings.append(
            InspectionFinding(
                finding_id=f"FND-{FindingType.DELIVERY_QUANTITY_MISMATCH.value}",
                category="quality",
                severity="warning",
                summary=delivery_res.explanation,
                observed_value=delivery_res.observed_quantity,
                expected_value=delivery_res.ordered_quantity,
                evidence_refs=[fallback_ev],
                recommended_action="Obtain complete delivery receipt and physical unit count.",
            )
        )
        add_req(
            "delivery_receipt",
            "Provide the signed delivery receipt and physical crate/unit count.",
            delivery_res.explanation,
            priority="high",
        )
    if intent == InspectionIntent.DELIVERY_RECEIVING and delivery_res.observed_quantity is None:
        add_req(
            "quantity",
            "Capture a photo of the delivery packing slip or physical unit count.",
            "Observed quantity is required for DELIVERY_RECEIVING verification.",
            priority="high",
        )

    # 6. Schedule prerequisite & exposure findings (prerequisites block INSTALLATION_CHECK)
    if intent == InspectionIntent.INSTALLATION_CHECK and schedule_res.unresolved_prerequisites:
        confirmed_findings.append(
            InspectionFinding(
                finding_id=f"FND-{FindingType.UNRESOLVED_PREREQUISITE.value}",
                category="schedule",
                severity="critical",
                summary=(
                    f"Unresolved schedule prerequisite(s) before installation: "
                    f"{schedule_res.unresolved_prerequisites}"
                ),
                evidence_refs=[fallback_ev],
                recommended_action="Complete prerequisite schedule activities before installing equipment.",
            )
        )

    if confirmed_findings and (schedule_res.directly_affected or schedule_res.transitively_exposed):
        confirmed_findings.append(
            InspectionFinding(
                finding_id=f"FND-{FindingType.SCHEDULE_DEPENDENCY_EXPOSURE.value}",
                category="schedule",
                severity="warning",
                summary=schedule_res.explanation,
                evidence_refs=[fallback_ev],
                recommended_action="Notify project controls of downstream schedule exposure.",
            )
        )

    # 7. Decision gates & status precedence
    has_identity_conflict = entity_res.status == EntityMatchStatus.CONFLICTING_IDENTIFIERS
    has_confirmed_mismatch = any(
        f.severity == "critical" or f.category in ("specification", "location", "quality")
        for f in confirmed_findings
    )
    missing_model = any(
        c.attribute == "model_number" and c.status == SpecCheckStatus.MISSING_OBSERVATION
        for c in spec_checks
    )
    missing_model_under_install = intent == InspectionIntent.INSTALLATION_CHECK and missing_model
    missing_delivery_evidence = intent == InspectionIntent.DELIVERY_RECEIVING and (
        delivery_res.observed_quantity is None
        or missing_model
        or delivery_res.status in ("ABSTAINED", "PARTIAL_DELIVERY")
    )
    spatial_missing_for_intent = (
        spatial_res.status == "STALE"
        or (spatial_res.status == "UNKNOWN" and intent != InspectionIntent.GENERAL_OBSERVATION)
    )
    has_missing_critical = (
        asset is None
        or spatial_missing_for_intent
        or missing_model_under_install
        or missing_delivery_evidence
        or any(c.status in (SpecCheckStatus.MISSING_REQUIREMENT, SpecCheckStatus.INCOMPARABLE) for c in spec_checks)
    )

    if (
        has_identity_conflict
        or spatial_res.status == "CONFLICT"
        or ((doc_auth.conflicts or relevant_unapproved) and not has_confirmed_mismatch)
    ):
        status = InspectionStatus.HUMAN_REVIEW_REQUIRED
        rec_action = "Escalate conflicting evidence or document authority to site engineer."
    elif has_confirmed_mismatch:
        status = InspectionStatus.MISMATCH_DETECTED
        rec_action = confirmed_findings[0].recommended_action
    elif has_missing_critical:
        status = InspectionStatus.NEEDS_MORE_EVIDENCE
        rec_action = (
            evidence_requests[0].prompt_for_user
            if evidence_requests
            else "Provide additional evidence to complete verification."
        )
    else:
        status = InspectionStatus.VERIFIED_AGAINST_RECORDS
        rec_action = (
            "Records match available observations for selected scope. "
            "Submit to qualified human supervisor before physical installation."
        )

    # Component-level heuristic confidence (never hides missing critical gates)
    ent_factor = entity_res.candidates[0].match_score if entity_res.candidates else 0.0
    loc_factor = 1.0 if spatial_res.status in ("MATCH", "STAGED_FOR_INTENT") else 0.2
    spec_total = max(1, len(spec_checks))
    spec_cov = sum(1 for c in spec_checks if c.status in (SpecCheckStatus.MATCH, SpecCheckStatus.MISMATCH)) / spec_total
    obs_conf = (
        sum(o.confidence_assessment.heuristic_score for o in observations) / len(observations)
        if observations
        else 0.0
    )
    heuristic_score = round(min(ent_factor if asset else 0.3, 0.35 * ent_factor + 0.25 * loc_factor + 0.2 * spec_cov + 0.2 * obs_conf), 3)

    confidence = ConfidenceAssessment(
        heuristic_score=heuristic_score,
        is_calibrated=False,
        calibration_note=(
            "Heuristic gated inspection confidence (not an empirically calibrated probability). "
            "High-confidence mismatches remain MISMATCH_DETECTED."
        ),
        factors={
            "entity_resolution": round(ent_factor, 3),
            "location_evidence": round(loc_factor, 3),
            "spec_coverage": round(spec_cov, 3),
            "observation_quality": round(obs_conf, 3),
        },
    )

    explanation = StructuredExplanation(
        what_observed=f"Observations ({', '.join(obs_ids)}): entity={entity_res.status.value}, location={spatial_res.observed_location_id or 'UNKNOWN'}.",
        what_records_require=(
            f"Asset {asset.tag_number} ({asset.model_number}) planned at {asset.planned_location_id} under {doc_auth.selected_revision or 'N/A'}."
            if asset
            else "No unambiguous asset record resolved."
        ),
        what_differs=(
            "; ".join(f.summary for f in confirmed_findings)
            if confirmed_findings
            else "No confirmed discrepancies."
        ),
        why_it_matters=schedule_res.explanation,
        what_remains_uncertain=(
            "; ".join(f.summary for f in unresolved_findings)
            if unresolved_findings
            else "No unresolved gaps for selected scope."
        ),
        recommended_action=rec_action,
    )

    return InspectionResult(
        inspection_id=inspection_id,
        project_id=bundle.project.project_id,
        intent=intent,
        observation_ids=obs_ids,
        matched_asset=entity_res.candidates[0] if asset and entity_res.candidates else None,
        candidate_matches=entity_res.candidates,
        status=status,
        installation_approved=False,
        entity_resolution=entity_res,
        document_authority=doc_auth,
        spec_checks=spec_checks,
        spatial_verification=spatial_res,
        temporal_verification=temporal_res,
        delivery_reconciliation=delivery_res,
        schedule_impact=schedule_res,
        observed_attributes=all_obs_attrs,
        expected_attributes={
            "asset_id": asset.asset_id if asset else None,
            "model_number": asset.model_number if asset else None,
            "planned_location_id": asset.planned_location_id if asset else None,
            "spec_attributes": ctx.specification.attributes if ctx.specification else {},
        },
        findings=confirmed_findings,
        unresolved_findings=unresolved_findings,
        evidence_references=all_ev_refs or [fallback_ev],
        confidence_assessment=confidence,
        missing_information=evidence_requests,
        explanation=explanation,
        recommended_action=rec_action,
        human_review_required=True,
        potentially_affected_activities=sorted(
            set(schedule_res.directly_affected + schedule_res.transitively_exposed)
        ),
        result_version=result_version,
    )
