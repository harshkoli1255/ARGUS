"""Deterministic adaptive evidence request generator."""

import uuid

from argus.schemas.inspection import (
    EvidenceRequest,
    ImageQualityReport,
    PerceptionConflict,
)


def generate_evidence_requests(
    observation_id: str,
    missing_fields: list[str],
    quality_reports: list[ImageQualityReport],
    conflicts: list[PerceptionConflict],
    existing_requests: list[EvidenceRequest] | None = None,
) -> list[EvidenceRequest]:
    """Generate targeted, non-repetitive requests for missing or conflicting evidence."""
    already_requested = {r.missing_field for r in (existing_requests or [])}
    requests: list[EvidenceRequest] = []

    def add_req(field: str, prompt: str, reason: str, priority: str = "high") -> None:
        if field in already_requested:
            return
        already_requested.add(field)
        requests.append(
            EvidenceRequest(
                request_id=f"REQ-{uuid.uuid4().hex[:8].upper()}",
                missing_field=field,
                prompt_for_user=prompt,
                reason=reason,
                accepted_modalities=["image", "qr"],
                priority=priority,  # type: ignore[arg-type]
                observation_id=observation_id,
            )
        )

    for conflict in conflicts:
        add_req(
            field=f"resolve_conflict:{conflict.attribute_name}",
            prompt=(
                f"Capture a clear close-up photograph or secondary marker to resolve "
                f"conflicting '{conflict.attribute_name}' values."
            ),
            reason=conflict.summary,
            priority="high",
        )

    any_blurry = any(q.is_blurry for q in quality_reports)
    any_dark = any(q.is_too_dark for q in quality_reports)

    if "asset_tag" in missing_fields:
        hint = "in better lighting" if any_dark else ("holding camera steady" if any_blurry else "clearly framed")
        add_req(
            field="asset_tag",
            prompt=f"Capture the complete equipment tag/nameplate {hint}.",
            reason="No equipment asset tag was reliably extracted from the supplied image(s).",
            priority="high",
        )
    if "serial_number" in missing_fields:
        add_req(
            field="serial_number",
            prompt="Capture a close-up photograph of the equipment serial number.",
            reason="Serial number is missing or unreadable in current evidence.",
            priority="medium",
        )
    if "location_marker" in missing_fields:
        add_req(
            field="location_marker",
            prompt="Scan or photograph the installation zone QR location marker.",
            reason="Equipment presence in a photo does not establish its physical zone.",
            priority="high",
        )

    return requests
