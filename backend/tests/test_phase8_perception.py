"""Phase 8 perception, OCR fallback, evidence fusion, and unknown-asset isolation tests."""

from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from argus.evidence.graph import ConstructionEvidenceGraph
from argus.perception.evidence_fusion import fuse_evidence
from argus.perception.image_quality import assess_image_quality
from argus.perception.ocr_provider import is_tesseract_available, run_local_ocr
from argus.providers.local_provider import LocalProjectContextProvider
from argus.reasoning.decision_engine import run_contextual_reasoning
from argus.schemas.inspection import (
    AttributeEvidenceState,
    ConfidenceAssessment,
    ExtractedAttribute,
    ImageQualityReport,
    InspectionIntent,
    InspectionStatus,
    PerceptionResult,
)


def test_glare_clipped_highlight_detection(tmp_path: Path) -> None:
    """Localized specular glare on a normal-brightness nameplate is flagged."""
    img = np.full((360, 640, 3), 130, dtype=np.uint8)
    # Add a 10% clipped white glare patch (>= 250)
    img[40:140, 100:340] = 255
    p = tmp_path / "glare_nameplate.png"
    cv2.imwrite(str(p), img)

    report = assess_image_quality(p, image_id="IMG-GLARE")
    assert report.is_overexposed is True
    assert any("glare" in lim.lower() or "clipped" in lim.lower() for lim in report.limitations)
    assert any("glare" in act.lower() for act in report.suggested_actions)


def test_rotated_nameplate_ocr_fallback(tmp_path: Path) -> None:
    """90-degree rotated nameplate text triggers orientation fallback when Tesseract is present."""
    if not is_tesseract_available():
        return
    im = Image.new("RGB", (520, 220), (248, 250, 252))
    draw = ImageDraw.Draw(im)
    fnt = ImageFont.load_default(size=24)
    draw.text((24, 30), "TAG: APEX-CH-401", fill=(15, 23, 42), font=fnt)
    draw.text((24, 80), "MODEL: SYNTH-CHX-1200", fill=(15, 23, 42), font=fnt)
    draw.text((24, 130), "VOLTAGE: 480V 3-PHASE", fill=(15, 23, 42), font=fnt)
    rotated = im.rotate(90, expand=True)
    p = tmp_path / "rotated_90.png"
    rotated.save(p)

    ocr = run_local_ocr(p, image_id="IMG-ROT90")
    assert ocr.provider_available is True
    assert ocr.word_count >= 3


def test_multi_image_contradiction_and_same_image_lineage() -> None:
    """Conflicting values across images surface PerceptionConflict; same-image agreement is noted."""
    q1 = ImageQualityReport(
        image_id="IMG-1", width=640, height=480, blur_laplacian_var=120.0,
        is_blurry=False, mean_brightness=140.0, is_too_dark=False,
        is_overexposed=False, contrast_std=40.0, overall_quality="good",
    )
    q2 = q1.model_copy(update={"image_id": "IMG-2"})

    attrs = [
        ExtractedAttribute(
            name="asset_tag", value="APEX-CH-401", extraction_method="ocr", confidence_factor=0.85,
            source_image_id="IMG-1", evidence_state=AttributeEvidenceState.OBSERVED,
        ),
        ExtractedAttribute(
            name="asset_tag", value="APEX-CH-401", extraction_method="gemini_vision", confidence_factor=0.9,
            source_image_id="IMG-1", evidence_state=AttributeEvidenceState.OBSERVED,
        ),
        ExtractedAttribute(
            name="voltage_v", value=480, unit="V", extraction_method="ocr", confidence_factor=0.85,
            source_image_id="IMG-1", evidence_state=AttributeEvidenceState.OBSERVED,
        ),
        ExtractedAttribute(
            name="voltage_v", value=208, unit="V", extraction_method="gemini_vision", confidence_factor=0.9,
            source_image_id="IMG-2", evidence_state=AttributeEvidenceState.OBSERVED,
        ),
    ]
    fused, _, conflicts = fuse_evidence(attrs, decoded_markers=[], quality_reports=[q1, q2])
    by_name = {f.name: f for f in fused}
    assert any("not statistically independent" in lim for lim in by_name["asset_tag"].limitations)
    assert by_name["voltage_v"].evidence_state == AttributeEvidenceState.CONFLICTING
    assert any(c.attribute_name == "voltage_v" for c in conflicts)


def test_unknown_equipment_never_forces_match_and_preserves_clearance_gate() -> None:
    """Unknown equipment outside project records must abstain and never approve installation."""
    provider = LocalProjectContextProvider(Path("../data/sample_projects"))
    bundle = provider.get_project_context("PROJECT-APEX")
    graph = ConstructionEvidenceGraph(bundle)

    obs = PerceptionResult(
        observation_id="OBS-UNKNOWN-01",
        project_id="PROJECT-APEX",
        confidence_assessment=ConfidenceAssessment(
            heuristic_score=0.75,
            band="medium",
            rationale="Synthetic unknown asset test",
        ),
        perception_status="OBSERVATION_READY",
        model_availability="local_only",
        extracted_attributes=[
            ExtractedAttribute(
                name="asset_tag", value="UNREG-VALVE-999", extraction_method="ocr", confidence_factor=0.85,
                source_image_id="IMG-UNK", evidence_state=AttributeEvidenceState.OBSERVED,
            ),
            ExtractedAttribute(
                name="model_number", value="ACME-9000", extraction_method="ocr", confidence_factor=0.85,
                source_image_id="IMG-UNK", evidence_state=AttributeEvidenceState.OBSERVED,
            ),
        ],
    )
    res = run_contextual_reasoning(
        inspection_id="INSP-UNK-01",
        bundle=bundle,
        graph=graph,
        observations=[obs],
        intent=InspectionIntent.INSTALLATION_CHECK,
    )
    assert res.status == InspectionStatus.NEEDS_MORE_EVIDENCE
    assert res.installation_approved is False
    assert res.matched_asset is None
