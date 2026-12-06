"""Deterministic evidence fusion engine with source-lineage and contradiction detection."""

import uuid
from typing import Any

from argus.perception.normalization import normalize_identifier, normalize_quantity
from argus.schemas.inspection import (
    AttributeEvidenceState,
    DecodedMarker,
    ExtractedAttribute,
    FusedAttribute,
    ImageQualityReport,
    PerceptionConflict,
)


def _norm_for_compare(attr_name: str, val: Any, unit: str | None) -> tuple[Any, str | None]:
    """Normalize an attribute value for comparison while preserving raw values."""
    if isinstance(val, (int, float)) or unit is not None:
        norm_val, norm_unit, _ = normalize_quantity(val, unit)
        return norm_val, norm_unit
    if attr_name in ("asset_tag", "model_number", "serial_number", "location_marker", "po_line_id"):
        return normalize_identifier(str(val)), None
    return str(val).strip(), None


def fuse_evidence(
    extracted_attributes: list[ExtractedAttribute],
    decoded_markers: list[DecodedMarker],
    quality_reports: list[ImageQualityReport],
    user_location_marker: str | None = None,
    user_asset_tag_hint: str | None = None,
) -> tuple[list[FusedAttribute], dict[str, Any], list[PerceptionConflict]]:
    """Reconcile QR, OCR, Gemini vision, and user hints without double-counting same-image agreement."""
    candidates: list[ExtractedAttribute] = list(extracted_attributes)

    # Convert valid/cross-project QR markers into explicit ExtractedAttribute candidates
    for qr in decoded_markers:
        if qr.marker_role == "equipment" and qr.identifier_in_payload:
            candidates.append(
                ExtractedAttribute(
                    name="asset_tag",
                    value=qr.identifier_in_payload,
                    raw_text=qr.raw_payload,
                    extraction_method="qr_decoder",
                    confidence_factor=0.95,
                    source_image_id=qr.image_id,
                    bounding_region=qr.bounding_box,
                    evidence_state=AttributeEvidenceState.OBSERVED,
                )
            )
            if qr.parsed_payload and qr.parsed_payload.get("model"):
                candidates.append(
                    ExtractedAttribute(
                        name="model_number",
                        value=str(qr.parsed_payload["model"]),
                        raw_text=qr.raw_payload,
                        extraction_method="qr_decoder",
                        confidence_factor=0.95,
                        source_image_id=qr.image_id,
                        bounding_region=qr.bounding_box,
                        evidence_state=AttributeEvidenceState.OBSERVED,
                    )
                )
        elif qr.marker_role == "location" and qr.identifier_in_payload:
            candidates.append(
                ExtractedAttribute(
                    name="location_marker",
                    value=qr.identifier_in_payload,
                    raw_text=qr.raw_payload,
                    extraction_method="qr_decoder",
                    confidence_factor=0.95,
                    source_image_id=qr.image_id,
                    bounding_region=qr.bounding_box,
                    evidence_state=AttributeEvidenceState.OBSERVED,
                )
            )

    if user_location_marker:
        candidates.append(
            ExtractedAttribute(
                name="location_marker",
                value=user_location_marker,
                raw_text=user_location_marker,
                extraction_method="user_input",
                confidence_factor=0.8,
                evidence_state=AttributeEvidenceState.OBSERVED,
            )
        )
    if user_asset_tag_hint:
        candidates.append(
            ExtractedAttribute(
                name="asset_tag_hint",
                value=user_asset_tag_hint,
                raw_text=user_asset_tag_hint,
                extraction_method="user_input",
                confidence_factor=0.75,
                evidence_state=AttributeEvidenceState.OBSERVED,
            )
        )

    quality_by_img = {q.image_id: q for q in quality_reports}
    grouped: dict[str, list[ExtractedAttribute]] = {}
    for item in candidates:
        grouped.setdefault(item.name, []).append(item)

    fused: list[FusedAttribute] = []
    normalized_map: dict[str, Any] = {}
    conflicts: list[PerceptionConflict] = []

    for attr_name, items in grouped.items():
        norm_values: dict[str, tuple[Any, str | None, ExtractedAttribute]] = {}
        methods: list[str] = []
        image_ids: list[str] = []
        q_notes: list[str] = []

        for item in items:
            if item.extraction_method not in methods:
                methods.append(item.extraction_method)
            if item.source_image_id and item.source_image_id not in image_ids:
                image_ids.append(item.source_image_id)
                q = quality_by_img.get(item.source_image_id)
                if q and q.limitations:
                    q_notes.extend(q.limitations)

            nv, nu = _norm_for_compare(attr_name, item.value, item.unit)
            key = f"{nv}|{nu}"
            if key not in norm_values:
                norm_values[key] = (nv, nu, item)

        if len(norm_values) > 1:
            # Contradiction detected! Preserve all conflicting values honestly.
            vals = [v[0] for v in norm_values.values()]
            primary = items[0]
            nv0, nu0, _ = next(iter(norm_values.values()))
            conflicts.append(
                PerceptionConflict(
                    conflict_id=f"CONF-{uuid.uuid4().hex[:8].upper()}",
                    attribute_name=attr_name,
                    summary=f"Conflicting values observed for '{attr_name}': {vals}",
                    conflicting_values=vals,
                    source_methods=methods,
                    source_image_ids=image_ids,
                    severity="critical" if attr_name in ("asset_tag", "model_number", "location_marker", "voltage") else "warning",
                )
            )
            fused.append(
                FusedAttribute(
                    name=attr_name,
                    raw_value=primary.value,
                    normalized_value=nv0,
                    unit=nu0 or primary.unit,
                    evidence_state=AttributeEvidenceState.CONFLICTING,
                    extraction_methods=methods,
                    source_image_ids=image_ids,
                    image_region=primary.bounding_region,
                    quality_indicators=sorted(set(q_notes)),
                    alternative_values=vals[1:],
                    conflict_reason=f"Multiple distinct values observed across {methods}",
                )
            )
        else:
            nv0, nu0, primary = next(iter(norm_values.values()))
            # Check if corroborated across distinct methods (still note same-image lineage!)
            if primary.evidence_state == AttributeEvidenceState.INFERRED:
                state = AttributeEvidenceState.INFERRED
            elif len(methods) > 1:
                state = AttributeEvidenceState.CORROBORATED
            else:
                state = AttributeEvidenceState.OBSERVED

            limitations = sorted(set(q_notes))
            if len(methods) > 1 and len(image_ids) == 1:
                limitations.append(
                    "Corroborated across multiple extractors on the same image (not statistically independent)."
                )

            fused.append(
                FusedAttribute(
                    name=attr_name,
                    raw_value=primary.value,
                    normalized_value=nv0,
                    unit=nu0 or primary.unit,
                    evidence_state=state,
                    extraction_methods=methods,
                    source_image_ids=image_ids,
                    image_region=primary.bounding_region,
                    quality_indicators=sorted(set(q_notes)),
                    limitations=limitations,
                )
            )
            normalized_map[attr_name] = nv0

    # Cross-project or invalid QR markers also generate explicit conflicts
    for qr in decoded_markers:
        if qr.validation_status == "cross_project_mismatch":
            conflicts.append(
                PerceptionConflict(
                    conflict_id=f"CONF-{uuid.uuid4().hex[:8].upper()}",
                    attribute_name="project_id",
                    summary=(
                        f"QR marker belongs to '{qr.project_id_in_payload}', "
                        f"not current project."
                    ),
                    conflicting_values=[qr.project_id_in_payload],
                    source_methods=["qr_decoder"],
                    source_image_ids=[qr.image_id],
                    severity="critical",
                )
            )

    return fused, normalized_map, conflicts
