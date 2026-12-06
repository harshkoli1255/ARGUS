"""Genuine QR decoding engine using OpenCV QRCodeDetector.

Treats all QR payloads as untrusted data. Never opens URLs.
Never infers identifiers from filenames.
"""

import json
import uuid
from pathlib import Path
from typing import Any

import cv2

from argus.schemas.domain import ProjectContextBundle
from argus.schemas.inspection import BoundingRegion, DecodedMarker


def _points_to_bbox(pts: Any, width: int, height: int) -> BoundingRegion | None:
    """Convert OpenCV polygon points to normalized BoundingRegion."""
    if pts is None or width <= 0 or height <= 0:
        return None
    xs = [float(p[0]) for p in pts]
    ys = [float(p[1]) for p in pts]
    x_min = max(0.0, min(xs) / width)
    y_min = max(0.0, min(ys) / height)
    x_max = min(1.0, max(xs) / width)
    y_max = min(1.0, max(ys) / height)
    return BoundingRegion(
        x=round(x_min, 4),
        y=round(y_min, 4),
        w=round(max(0.0, x_max - x_min), 4),
        h=round(max(0.0, y_max - y_min), 4),
    )


def _validate_payload(
    raw: str,
    expected_project_id: str,
    context_bundle: ProjectContextBundle | None,
) -> tuple[dict[str, Any] | None, str, str | None, str | None, str]:
    """Parse untrusted QR payload and validate against expected project schema."""
    try:
        parsed = json.loads(raw)
        if not isinstance(parsed, dict):
            return None, "invalid", None, None, "invalid_format"
    except json.JSONDecodeError:
        return None, "invalid", None, None, "invalid_format"

    payload_project = parsed.get("project_id")
    if payload_project and payload_project != expected_project_id:
        ident = parsed.get("tag_number") or parsed.get("location_id") or parsed.get("marker")
        role = "equipment" if "tag_number" in parsed else ("location" if "location_id" in parsed else "unknown")
        return parsed, role, str(payload_project), str(ident) if ident else None, "cross_project_mismatch"

    if "tag_number" in parsed:
        tag = str(parsed["tag_number"])
        known = True
        if context_bundle is not None:
            known = any(a.tag_number == tag for a in context_bundle.assets)
        return parsed, "equipment", payload_project, tag, "valid" if known else "unknown_identifier"

    if "location_id" in parsed or "marker" in parsed:
        loc_id = str(parsed.get("location_id") or parsed.get("marker"))
        known = True
        if context_bundle is not None:
            known = any(
                loc.location_id == loc_id or loc.marker_code == loc_id
                for loc in context_bundle.locations
            )
        return parsed, "location", payload_project, loc_id, "valid" if known else "unknown_identifier"

    return parsed, "unknown", payload_project, None, "invalid_format"


def decode_qr_markers(
    image_path: Path,
    image_id: str,
    expected_project_id: str,
    context_bundle: ProjectContextBundle | None = None,
) -> list[DecodedMarker]:
    """Detect and decode single or multiple QR markers from actual image bytes."""
    img = cv2.imread(str(image_path))
    if img is None:
        return []

    height, width = img.shape[:2]
    detector = cv2.QRCodeDetector()
    found: dict[str, tuple[Any, str]] = {}

    # Try multi-QR first, then single-QR, then rotated variants for tilted markers
    for angle in (0, 90, 180, 270):
        candidate_img = img
        if angle == 90:
            candidate_img = cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
        elif angle == 180:
            candidate_img = cv2.rotate(img, cv2.ROTATE_180)
        elif angle == 270:
            candidate_img = cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)

        ok, decoded_info, points, _ = detector.detectAndDecodeMulti(candidate_img)
        if ok and decoded_info:
            for idx, text in enumerate(decoded_info):
                if text and text not in found:
                    pts = points[idx] if points is not None and idx < len(points) else None
                    found[text] = (pts if angle == 0 else None, text)

        if not found:
            text, pts, _ = detector.detectAndDecode(candidate_img)
            if text and text not in found:
                pt_arr = pts[0] if pts is not None and len(pts) > 0 else None
                found[text] = (pt_arr if angle == 0 else None, text)

        if found:
            break

    results: list[DecodedMarker] = []
    for raw_text, (pts, _) in found.items():
        parsed, role, proj_id, ident, val_status = _validate_payload(
            raw_text, expected_project_id, context_bundle
        )
        results.append(
            DecodedMarker(
                marker_id=f"QR-{uuid.uuid4().hex[:8].upper()}",
                image_id=image_id,
                raw_payload=raw_text,
                parsed_payload=parsed,
                marker_role=role,  # type: ignore[arg-type]
                project_id_in_payload=proj_id,
                identifier_in_payload=ident,
                validation_status=val_status,  # type: ignore[arg-type]
                bounding_box=_points_to_bbox(pts, width, height),
                is_physical_colocation_proof=False,
            )
        )
    return results
