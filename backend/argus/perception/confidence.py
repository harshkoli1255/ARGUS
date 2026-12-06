"""Explainable heuristic perception confidence and status determination."""

from argus.schemas.inspection import (
    ConfidenceAssessment,
    DecodedMarker,
    FusedAttribute,
    ImageQualityReport,
    OCRResult,
    PerceptionConflict,
    PerceptionStatus,
)


def assess_perception_confidence(
    quality_reports: list[ImageQualityReport],
    ocr_results: list[OCRResult],
    decoded_markers: list[DecodedMarker],
    fused_attributes: list[FusedAttribute],
    conflicts: list[PerceptionConflict],
    gemini_used: bool,
) -> tuple[ConfidenceAssessment, list[str], PerceptionStatus]:
    """Compute explainable heuristic confidence (is_calibrated=False) and perception status."""
    # Image quality factor
    q_scores = {"good": 1.0, "fair": 0.65, "poor": 0.25}
    quality_factor = (
        sum(q_scores.get(q.overall_quality, 0.5) for q in quality_reports) / len(quality_reports)
        if quality_reports
        else 0.0
    )

    # Extraction completeness against critical fields
    present_names = {a.name for a in fused_attributes}
    critical_fields = ["asset_tag", "model_number", "serial_number", "location_marker"]
    missing = [f for f in critical_fields if f not in present_names]
    completeness_factor = (len(critical_fields) - len(missing)) / len(critical_fields)

    # OCR readability factor
    ocr_confs = [o.heuristic_mean_confidence for o in ocr_results if o.heuristic_mean_confidence is not None]
    ocr_factor = sum(ocr_confs) / len(ocr_confs) if ocr_confs else 0.0

    # QR validation factor
    qr_valid = any(m.validation_status == "valid" for m in decoded_markers)
    qr_factor = 1.0 if qr_valid else (0.2 if decoded_markers else 0.0)

    # Agreement / conflict penalty
    conflict_penalty = min(0.6, 0.3 * len(conflicts))
    agreement_factor = max(0.0, 1.0 - conflict_penalty)

    raw_score = (
        0.25 * quality_factor
        + 0.35 * completeness_factor
        + 0.15 * max(ocr_factor, 0.7 if gemini_used else 0.0)
        + 0.10 * qr_factor
        + 0.15 * agreement_factor
    )
    heuristic_score = round(max(0.0, min(1.0, raw_score)), 3)

    factors = {
        "image_quality": round(quality_factor, 3),
        "attribute_completeness": round(completeness_factor, 3),
        "ocr_readability": round(ocr_factor, 3),
        "qr_validation": round(qr_factor, 3),
        "evidence_agreement": round(agreement_factor, 3),
    }

    assessment = ConfidenceAssessment(
        heuristic_score=heuristic_score,
        is_calibrated=False,
        calibration_note=(
            "Heuristic factor-weighted perception score (quality, completeness, OCR, QR, "
            "agreement). Not an empirically calibrated probability."
        ),
        factors=factors,
    )

    if conflicts:
        status = PerceptionStatus.HUMAN_REVIEW_REQUIRED
    elif "asset_tag" not in present_names and "model_number" not in present_names:
        status = PerceptionStatus.NEEDS_MORE_EVIDENCE
    elif missing:
        status = PerceptionStatus.PARTIAL_OBSERVATION
    else:
        status = PerceptionStatus.OBSERVATION_READY

    return assessment, missing, status
