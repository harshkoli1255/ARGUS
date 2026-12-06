"""Deterministic attribute extraction from local OCR raw text."""

import re

from argus.schemas.inspection import AttributeEvidenceState, ExtractedAttribute

_PATTERNS: list[tuple[str, re.Pattern[str], str | None]] = [
    ("asset_tag", re.compile(r"(?:TAG|ASSET)\s*[:#]?\s*([A-Z0-9_-]{4,32})", re.IGNORECASE), None),
    ("model_number", re.compile(r"(?:MODEL|MOD)\s*[:#]?\s*([A-Z0-9_-]{4,40})", re.IGNORECASE), None),
    ("serial_number", re.compile(r"(?:SERIAL|S/N|SN)\s*[:#]?\s*([A-Z0-9_-]{4,40})", re.IGNORECASE), None),
    ("manufacturer", re.compile(r"(?:MFR|MANUFACTURER)\s*[:#]?\s*([A-Za-z0-9 .,&-]{3,60})", re.IGNORECASE), None),
    ("category", re.compile(r"(?:CATEGORY|TYPE)\s*[:#]?\s*([A-Za-z0-9 /-]{3,40})", re.IGNORECASE), None),
    ("po_line_id", re.compile(r"(?:PO\s*LINE|LINE)\s*[:#]?\s*(PO-LINE-\d+|MER-LINE-\d+)", re.IGNORECASE), None),
    ("location_marker", re.compile(r"(QR-[A-Z0-9-]+|LOC-[A-Z0-9-]+|MER-F\d+-[A-Z0-9-]+)", re.IGNORECASE), None),
    ("voltage", re.compile(r"(\d+(?:\.\d+)?)\s*(kV|V)\b", re.IGNORECASE), "V"),
    ("current_rating", re.compile(r"(\d+(?:\.\d+)?)\s*(mA|A)\b", re.IGNORECASE), "A"),
    ("power_rating", re.compile(r"(\d+(?:\.\d+)?)\s*(MVA|kVA|VA|MW|kW|W)\b", re.IGNORECASE), None),
    ("quantity", re.compile(r"(?:QTY|QUANTITY)\s*[:#]?\s*(\d+(?:\.\d+)?)\b", re.IGNORECASE), None),
]


def parse_ocr_attributes(
    raw_text: str,
    image_id: str,
    ocr_confidence: float | None = None,
) -> list[ExtractedAttribute]:
    """Parse structured candidate attributes from OCR raw text."""
    if not raw_text.strip():
        return []

    conf = ocr_confidence if ocr_confidence is not None else 0.55
    extracted: list[ExtractedAttribute] = []
    seen: set[tuple[str, str]] = set()

    for attr_name, pattern, default_unit in _PATTERNS:
        for match in pattern.finditer(raw_text):
            val = match.group(1).strip()
            unit = match.group(2) if match.lastindex and match.lastindex >= 2 else default_unit
            if attr_name in ("voltage", "current_rating", "power_rating", "quantity"):
                try:
                    numeric_val: str | float = float(val)
                    if numeric_val.is_integer():
                        numeric_val = int(numeric_val)
                except ValueError:
                    numeric_val = val
                key = (attr_name, f"{numeric_val}:{unit}")
                if key in seen:
                    continue
                seen.add(key)
                extracted.append(
                    ExtractedAttribute(
                        name=attr_name,
                        value=numeric_val,
                        unit=unit,
                        raw_text=match.group(0).strip(),
                        extraction_method="local_ocr",
                        confidence_factor=round(min(1.0, max(0.1, conf)), 3),
                        source_image_id=image_id,
                        evidence_state=AttributeEvidenceState.OBSERVED,
                    )
                )
            else:
                key = (attr_name, val.upper())
                if key in seen:
                    continue
                seen.add(key)
                extracted.append(
                    ExtractedAttribute(
                        name=attr_name,
                        value=val,
                        unit=unit,
                        raw_text=match.group(0).strip(),
                        extraction_method="local_ocr",
                        confidence_factor=round(min(1.0, max(0.1, conf)), 3),
                        source_image_id=image_id,
                        evidence_state=AttributeEvidenceState.OBSERVED,
                    )
                )
    return extracted
