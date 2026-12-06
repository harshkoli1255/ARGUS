"""Phase 6 regression tests for delivery-receiving gates, adversarial inputs, and citation integrity."""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from argus.evidence.graph import ConstructionEvidenceGraph
from argus.providers.local_provider import LocalProjectContextProvider
from argus.reasoning.decision_engine import run_contextual_reasoning
from argus.schemas.domain import DeliveryRecord, PurchaseOrder, PurchaseOrderLine
from argus.schemas.inspection import (
    AttributeEvidenceState,
    ConfidenceAssessment,
    EvidenceReference,
    FusedAttribute,
    InspectionIntent,
    InspectionStatus,
    PerceptionResult,
    PerceptionStatus,
)


def _make_obs(
    project_id: str,
    asset_tag: str,
    location: str,
    attrs: dict[str, object],
    extraction_method: str = "ocr_nameplate",
) -> PerceptionResult:
    fused = [
        FusedAttribute(
            name="asset_tag",
            raw_value=asset_tag,
            normalized_value=asset_tag,
            evidence_state=AttributeEvidenceState.OBSERVED,
            extraction_methods=[extraction_method],
            source_image_id="IMG-GATE-TEST",
        ),
        FusedAttribute(
            name="location_marker",
            raw_value=location,
            normalized_value=location,
            evidence_state=AttributeEvidenceState.OBSERVED,
            extraction_methods=["qr_marker"],
            source_image_id="IMG-GATE-TEST",
        ),
    ]
    norm = {"asset_tag": asset_tag, "location_marker": location}
    for k, v in attrs.items():
        fused.append(
            FusedAttribute(
                name=k,
                raw_value=v,
                normalized_value=v,
                evidence_state=AttributeEvidenceState.OBSERVED,
                extraction_methods=[extraction_method],
                source_image_id="IMG-GATE-TEST",
            )
        )
        norm[k] = v

    return PerceptionResult(
        observation_id="OBS-GATE-001",
        project_id=project_id,
        created_at=datetime.now(UTC),
        normalized_attributes=norm,
        fused_attributes=fused,
        evidence_references=[
            EvidenceReference(
                source_id="IMG-GATE-TEST",
                source_type="image",
                document_name="gate_test.png",
                record_identifier="OBS-GATE-001",
                excerpt="Gate test observation",
                provenance=extraction_method,
            )
        ],
        confidence_assessment=ConfidenceAssessment(heuristic_score=0.9),
        perception_status=PerceptionStatus.OBSERVATION_READY,
        model_availability="deterministic_test",
    )


@pytest.fixture
def meridian_bundle():
    provider = LocalProjectContextProvider(Path(__file__).resolve().parents[2] / "data" / "sample_projects")
    return provider.get_project_context("PROJECT-MERIDIAN")


def test_delivery_receiving_all_eight_combinations(meridian_bundle):
    """Audit all 8 combinations of quantity, model, packaging label, and delivery receipt."""
    bundle = meridian_bundle.model_copy(deep=True)
    asset = bundle.assets[0]
    aid = asset.asset_id
    tag = asset.tag_number
    recv_loc = next((loc.location_id for loc in bundle.locations if "RECV" in loc.location_id), bundle.locations[0].location_id)
    # Clear any unresolved schedule prerequisites for this asset so delivery gates are isolated
    bundle.schedule_activities = []
    graph = ConstructionEvidenceGraph.from_bundle(bundle)

    # Ensure clean PO & delivery record for asset
    line_id = asset.po_line_id or f"LINE-{aid}"
    bundle.purchase_orders = [
        PurchaseOrder(
            po_id=f"PO-{aid}",
            po_number=f"PO-{aid}",
            project_id="PROJECT-MERIDIAN",
            vendor_name=asset.manufacturer,
            issued_date="2026-10-01",
            status="APPROVED",
            lines=[
                PurchaseOrderLine(
                    line_id=line_id,
                    po_id=f"PO-{aid}",
                    asset_id=aid,
                    item_description=asset.name,
                    expected_model_number=asset.model_number,
                    ordered_quantity=1,
                    unit="ea",
                )
            ],
        )
    ]
    bundle.deliveries = [
        DeliveryRecord(
            delivery_id=f"DEL-{aid}",
            project_id="PROJECT-MERIDIAN",
            po_id=f"PO-{aid}",
            po_line_id=line_id,
            asset_id=aid,
            received_quantity=1,
            received_at="2026-11-01T10:00:00Z",
            received_location_id=recv_loc,
            condition_notes="Intact",
        )
    ]

    # 1. Both quantity and model missing -> NEEDS_MORE_EVIDENCE
    r1 = run_contextual_reasoning(
        "INSP-D1", bundle, graph, [_make_obs("PROJECT-MERIDIAN", tag, recv_loc, {})],
        intent=InspectionIntent.DELIVERY_RECEIVING,
    )
    assert r1.status == InspectionStatus.NEEDS_MORE_EVIDENCE

    # 2. Quantity missing, model present -> NEEDS_MORE_EVIDENCE
    r2 = run_contextual_reasoning(
        "INSP-D2", bundle, graph,
        [_make_obs("PROJECT-MERIDIAN", tag, recv_loc, {"model_number": asset.model_number})],
        intent=InspectionIntent.DELIVERY_RECEIVING,
    )
    assert r2.status == InspectionStatus.NEEDS_MORE_EVIDENCE

    # 3. Model missing, quantity present -> NEEDS_MORE_EVIDENCE
    r3 = run_contextual_reasoning(
        "INSP-D3", bundle, graph,
        [_make_obs("PROJECT-MERIDIAN", tag, recv_loc, {"quantity": 1})],
        intent=InspectionIntent.DELIVERY_RECEIVING,
    )
    assert r3.status == InspectionStatus.NEEDS_MORE_EVIDENCE

    # 4. Both quantity and model present and matching -> VERIFIED_AGAINST_RECORDS (installation_approved=False)
    r4 = run_contextual_reasoning(
        "INSP-D4", bundle, graph,
        [_make_obs("PROJECT-MERIDIAN", tag, recv_loc, {"quantity": 1, "model_number": asset.model_number})],
        intent=InspectionIntent.DELIVERY_RECEIVING,
    )
    assert r4.status == InspectionStatus.VERIFIED_AGAINST_RECORDS
    assert r4.installation_approved is False

    # 5. Quantity conflicting (2 vs ordered 1) -> MISMATCH_DETECTED
    r5 = run_contextual_reasoning(
        "INSP-D5", bundle, graph,
        [_make_obs("PROJECT-MERIDIAN", tag, recv_loc, {"quantity": 2, "model_number": asset.model_number})],
        intent=InspectionIntent.DELIVERY_RECEIVING,
    )
    assert r5.status == InspectionStatus.MISMATCH_DETECTED

    # 6. Model conflicting -> MISMATCH_DETECTED
    r6 = run_contextual_reasoning(
        "INSP-D6", bundle, graph,
        [_make_obs("PROJECT-MERIDIAN", tag, recv_loc, {"quantity": 1, "model_number": "WRONG-MODEL-999"})],
        intent=InspectionIntent.DELIVERY_RECEIVING,
    )
    assert r6.status == InspectionStatus.MISMATCH_DETECTED

    # 7. Quantity comes only from packaging label -> retains scope limitation & never approves install
    r7 = run_contextual_reasoning(
        "INSP-D7", bundle, graph,
        [_make_obs("PROJECT-MERIDIAN", tag, recv_loc, {"quantity": 1, "model_number": asset.model_number}, extraction_method="packaging_label_ocr")],
        intent=InspectionIntent.DELIVERY_RECEIVING,
    )
    assert r7.status == InspectionStatus.VERIFIED_AGAINST_RECORDS
    assert r7.installation_approved is False
    assert r7.delivery_reconciliation is not None
    assert any("Packaging label" in lim for lim in r7.delivery_reconciliation.limitations)

    # 8. Delivery receipt missing (no deliveries recorded) -> NEEDS_MORE_EVIDENCE
    bundle_no_del = bundle.model_copy(deep=True)
    bundle_no_del.deliveries = []
    r8 = run_contextual_reasoning(
        "INSP-D8", bundle_no_del, ConstructionEvidenceGraph.from_bundle(bundle_no_del),
        [_make_obs("PROJECT-MERIDIAN", tag, recv_loc, {"quantity": 1, "model_number": asset.model_number})],
        intent=InspectionIntent.DELIVERY_RECEIVING,
    )
    assert r8.status == InspectionStatus.NEEDS_MORE_EVIDENCE


def test_multi_shipment_partial_delivery_balance(meridian_bundle):
    """Legitimate second shipment (prev_received=2 + obs_qty=2 == ordered=4) completes PO balance."""
    bundle = meridian_bundle.model_copy(deep=True)
    asset = bundle.assets[0]
    aid, tag = asset.asset_id, asset.tag_number
    recv_loc = "MER-F1-RECV"
    line_id = asset.po_line_id or f"LINE-{aid}"
    bundle.schedule_activities = []
    bundle.purchase_orders = [
        PurchaseOrder(
            po_id=f"PO-{aid}",
            po_number=f"PO-{aid}",
            project_id="PROJECT-MERIDIAN",
            vendor_name=asset.manufacturer,
            issued_date="2026-10-01",
            status="APPROVED",
            lines=[
                PurchaseOrderLine(
                    line_id=line_id,
                    po_id=f"PO-{aid}",
                    asset_id=aid,
                    item_description=asset.name,
                    expected_model_number=asset.model_number,
                    ordered_quantity=4,
                    unit="ea",
                )
            ],
        )
    ]
    bundle.deliveries = [
        DeliveryRecord(
            delivery_id="DEL-PART-1",
            project_id="PROJECT-MERIDIAN",
            po_id=f"PO-{aid}",
            po_line_id=line_id,
            asset_id=aid,
            received_quantity=2,
            received_at="2026-11-01T10:00:00Z",
            received_location_id=recv_loc,
            condition_notes="Shipment 1 of 2",
        )
    ]
    res = run_contextual_reasoning(
        "INSP-MULTI-DEL",
        bundle,
        ConstructionEvidenceGraph.from_bundle(bundle),
        [_make_obs("PROJECT-MERIDIAN", tag, recv_loc, {"quantity": 2, "model_number": asset.model_number})],
        intent=InspectionIntent.DELIVERY_RECEIVING,
    )
    assert res.status == InspectionStatus.VERIFIED_AGAINST_RECORDS
    assert res.installation_approved is False


def test_general_observation_and_unseen_project_generalization():
    """Verify GENERAL_OBSERVATION does not over-abstain and unseen synthetic IDs generalize cleanly."""
    from argus.schemas.domain import (
        Document,
        DocumentRevision,
        EquipmentAsset,
        EquipmentSpecification,
        Project,
        ProjectContextBundle,
        SiteLocation,
    )

    bundle = ProjectContextBundle(
        project=Project(
            project_id="PROJ-UNSEEN-912",
            name="Unseen Substation",
            code="UNS-912",
            facility_type="electrical_substation",
            location_summary="Zone B3",
            provenance_note="Synthetic generalization test",
        ),
        locations=[
            SiteLocation(
                location_id="ZONE-B3-BAY",
                project_id="PROJ-UNSEEN-912",
                building="B3",
                floor="Level 3",
                room="Bay 9",
                zone_name="Switchyard Bay",
                location_type="installation",
                marker_code="QR-UNSEEN-B3",
            )
        ],
        assets=[
            EquipmentAsset(
                asset_id="AST-RND-774",
                project_id="PROJ-UNSEEN-912",
                tag_number="TAG-K9-882",
                name="Dry Transformer",
                category="Transformer",
                manufacturer="VoltWorks",
                model_number="VW-TX-900",
                serial_number="SN-RND-551",
                planned_location_id="ZONE-B3-BAY",
                po_line_id="LINE-RND-774",
                spec_id="SPEC-RND-TX",
                status="STAGED",
                attributes={"voltage_v": 480},
            )
        ],
        specifications=[
            EquipmentSpecification(
                spec_id="SPEC-RND-TX",
                project_id="PROJ-UNSEEN-912",
                title="Transformer Spec",
                revision="Rev A",
                approved_date="2026-09-01",
                attributes={"category": "Transformer", "model_number": "VW-TX-900", "voltage_v": 480},
            )
        ],
        documents=[
            Document(
                document_id="DOC-RND-01",
                project_id="PROJ-UNSEEN-912",
                doc_number="E-912",
                title="Switchyard One-Line",
                doc_type="electrical_plan",
                current_revision="Rev A",
                revisions=[
                    DocumentRevision(
                        revision="Rev A",
                        issued_date="2026-09-01",
                        status="APPROVED",
                        summary="Issued for construction",
                        content_hash="sha256:abc",
                    )
                ],
            )
        ],
    )
    graph = ConstructionEvidenceGraph.from_bundle(bundle)
    obs = PerceptionResult(
        observation_id="OBS-RND-1",
        project_id="PROJ-UNSEEN-912",
        created_at=datetime.now(UTC),
        normalized_attributes={"asset_tag": "TAG-K9-882", "model_number": "VW-TX-900"},
        fused_attributes=[
            FusedAttribute(
                name="asset_tag",
                raw_value="TAG-K9-882",
                normalized_value="TAG-K9-882",
                evidence_state=AttributeEvidenceState.OBSERVED,
                extraction_methods=["ocr_nameplate"],
                source_image_id="IMG-RND",
            ),
            FusedAttribute(
                name="model_number",
                raw_value="VW-TX-900",
                normalized_value="VW-TX-900",
                evidence_state=AttributeEvidenceState.OBSERVED,
                extraction_methods=["ocr_nameplate"],
                source_image_id="IMG-RND",
            ),
        ],
        confidence_assessment=ConfidenceAssessment(heuristic_score=0.9),
        perception_status=PerceptionStatus.OBSERVATION_READY,
        model_availability="deterministic_test",
    )
    res_gen = run_contextual_reasoning(
        "INSP-RND-GEN", bundle, graph, [obs], intent=InspectionIntent.GENERAL_OBSERVATION
    )
    assert res_gen.status == InspectionStatus.VERIFIED_AGAINST_RECORDS
    assert res_gen.installation_approved is False

