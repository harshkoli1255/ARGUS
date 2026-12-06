"""Unit tests for core Pydantic data contracts."""

import pytest
from pydantic import ValidationError

from argus.schemas import (
    ConfidenceAssessment,
    EvidenceReference,
    InspectionFinding,
    InspectionResult,
    InspectionStatus,
)


def test_finding_requires_at_least_one_evidence_reference() -> None:
    with pytest.raises(ValidationError):
        InspectionFinding(
            finding_id="F-001",
            category="location",
            severity="critical",
            summary="Asset found on wrong floor.",
            evidence_refs=[],
            recommended_action="Stop rigging and relocate.",
        )


def test_confidence_assessment_defaults_to_uncalibrated() -> None:
    conf = ConfidenceAssessment(heuristic_score=0.82, factors={"ocr": 0.9, "match": 0.74})
    assert conf.is_calibrated is False
    assert "not an empirically calibrated probability" in conf.calibration_note.lower()


def test_inspection_result_contains_safety_disclaimer() -> None:
    ref = EvidenceReference(
        source_id="SRC-1",
        source_type="po_record",
        document_name="SYNTH-PO-2026-001",
        record_identifier="PO-LINE-001",
        excerpt="Expected model SYNTH-CHX-1200",
        provenance="synthetic_fixture",
    )
    finding = InspectionFinding(
        finding_id="F-002",
        category="identity",
        severity="info",
        summary="Model matches PO line.",
        observed_value="SYNTH-CHX-1200",
        expected_value="SYNTH-CHX-1200",
        evidence_refs=[ref],
        recommended_action="Proceed to human supervisor sign-off.",
    )
    result = InspectionResult(
        inspection_id="INSP-001",
        project_id="PROJECT-APEX",
        status=InspectionStatus.VERIFIED_AGAINST_RECORDS,
        findings=[finding],
        evidence_references=[ref],
        confidence_assessment=ConfidenceAssessment(heuristic_score=0.9),
        recommended_action="Submit for site engineer approval.",
    )
    assert "not an engineering" in result.safety_disclaimer.lower()
    assert result.human_review_required is True
