"""Reproducible synthetic dataset generator for ARGUS Phase 1.

Generates:
1. Project APEX (PROJECT-APEX): 30 assets, 50 PO lines, 20 specs, 30 deliveries,
   12 installation zones across 4 floors, 40 schedule activities, 4 SVG floor plans,
   multi-page PDFs, CSVs, evidence registry, and 32 physical observation images.
2. Project MERIDIAN (PROJECT-MERIDIAN): Second independent synthetic project
   proving dynamic multi-project loading without code changes.
3. data/DATASET_MANIFEST.json with record counts, SHA-256 hashes, and split metadata.

All records, vendors, model numbers, and images are 100% synthetic.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pymupdf
import qrcode
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

SYNTHETIC_NOTICE = (
    "SYNTHETIC DATA NOTICE: All identifiers, vendors, specifications, and schedules "
    "in this document are 100% fictional and created solely for ARGUS development and evaluation."
)


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hex digest for a file."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return f"sha256:{h.hexdigest()}"


def sha256_text(text: str) -> str:
    """Compute SHA-256 hex digest for text."""
    return f"sha256:{hashlib.sha256(text.encode('utf-8')).hexdigest()}"


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    """Write deterministic CSV output."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def write_multipage_pdf(
    path: Path,
    title: str,
    doc_number: str,
    revision: str,
    pages_lines: list[list[str]],
) -> None:
    """Render a clean multi-page PDF with headers, page numbers, and synthetic notice."""
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open()
    total_pages = len(pages_lines)
    for idx, lines in enumerate(pages_lines, start=1):
        page = doc.new_page(width=612, height=792)
        y = 42
        page.insert_text((40, y), f"{title} ({doc_number} | {revision})", fontsize=13, fontname="helv")
        y += 18
        page.insert_text((40, y), SYNTHETIC_NOTICE, fontsize=8, fontname="helv")
        y += 14
        page.draw_line((40, y), (572, y))
        y += 18
        for line in lines:
            if y > 735:
                break
            page.insert_text((40, y), line[:105], fontsize=9.5, fontname="cour")
            y += 14
        page.insert_text((40, 768), f"Page {idx} of {total_pages} | {doc_number}", fontsize=8, fontname="helv")
    doc.save(path)
    doc.close()


def render_svg_floor_plan(
    path: Path,
    project_name: str,
    floor_label: str,
    zones: list[dict[str, Any]],
    assets: list[dict[str, Any]],
) -> None:
    """Generate a logical SVG floor plan showing rooms, zones, QR markers, and planned assets."""
    path.parent.mkdir(parents=True, exist_ok=True)
    width, height = 960, 520
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
        '<rect width="100%" height="100%" fill="#0b1120"/>',
        f'<text x="28" y="34" fill="#e2e8f0" font-family="monospace" font-size="16" font-weight="bold">{project_name} — {floor_label} (SYNTHETIC LOGICAL PLAN)</text>',
        f'<text x="28" y="54" fill="#94a3b8" font-family="monospace" font-size="11">{SYNTHETIC_NOTICE}</text>',
    ]
    cols = max(1, len(zones))
    box_w = int((width - 80 - (cols - 1) * 20) / cols)
    for idx, zone in enumerate(zones):
        x = 40 + idx * (box_w + 20)
        y = 80
        box_h = 390
        parts.append(
            f'<rect x="{x}" y="{y}" width="{box_w}" height="{box_h}" rx="8" '
            'fill="#111a2e" stroke="#22d3ee" stroke-width="1.5"/>'
        )
        parts.append(
            f'<text x="{x + 14}" y="{y + 26}" fill="#22d3ee" font-family="monospace" '
            f'font-size="13" font-weight="bold">{zone["location_id"]}</text>'
        )
        parts.append(
            f'<text x="{x + 14}" y="{y + 46}" fill="#f8fafc" font-family="sans-serif" '
            f'font-size="12">{zone["room"]} ({zone["zone"]})</text>'
        )
        parts.append(
            f'<rect x="{x + 14}" y="{y + 60}" width="170" height="22" rx="4" fill="#0f172a" stroke="#f59e0b"/>'
        )
        parts.append(
            f'<text x="{x + 22}" y="{y + 75}" fill="#fcd34d" font-family="monospace" '
            f'font-size="10">MARKER: {zone["marker_code"]}</text>'
        )
        zone_assets = [a for a in assets if a["planned_location_id"] == zone["location_id"]]
        ay = y + 105
        for asset in zone_assets[:8]:
            parts.append(
                f'<rect x="{x + 14}" y="{ay}" width="{box_w - 28}" height="28" rx="4" '
                'fill="#1e293b" stroke="#475569"/>'
            )
            parts.append(
                f'<text x="{x + 22}" y="{ay + 18}" fill="#e2e8f0" font-family="monospace" '
                f'font-size="10">{asset["tag_number"]} · {asset["category"]}</text>'
            )
            ay += 34
    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")


def _make_qr_image(payload: str, label: str, out_path: Path) -> None:
    """Create a functional QR code image with a human-readable synthetic label."""
    qr = qrcode.QRCode(version=2, box_size=8, border=2)
    qr.add_data(payload)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    canvas = Image.new("RGB", (max(qr_img.width + 40, 320), qr_img.height + 64), "white")
    canvas.paste(qr_img, ((canvas.width - qr_img.width) // 2, 14))
    draw = ImageDraw.Draw(canvas)
    draw.text((16, qr_img.height + 24), label, fill="black")
    canvas.save(out_path)


def _make_nameplate_image(
    lines: list[str],
    out_path: Path,
    bg: tuple[int, int, int] = (232, 236, 242),
) -> Image.Image:
    """Render a synthetic equipment nameplate image."""
    img = Image.new("RGB", (560, 280), bg)
    draw = ImageDraw.Draw(img)
    draw.rectangle([10, 10, 550, 270], outline=(30, 41, 59), width=3)
    draw.rectangle([10, 10, 550, 48], fill=(15, 23, 42))
    draw.text((22, 22), "SYNTHETIC EQUIPMENT NAMEPLATE (DEMO)", fill=(34, 211, 238))
    y = 66
    for line in lines:
        draw.text((24, y), line, fill=(15, 23, 42))
        y += 28
    img.save(out_path)
    return img


def generate_apex_observations(
    obs_dir: Path,
    assets: list[dict[str, Any]],
    locations: list[dict[str, Any]],
    rng: random.Random,
) -> list[dict[str, Any]]:
    """Generate 32 reproducible synthetic & augmented observation images without leaking verdicts."""
    obs_dir.mkdir(parents=True, exist_ok=True)
    manifest_items: list[dict[str, Any]] = []

    def record(filename: str, modality: str, provenance: str, notes: str) -> None:
        fpath = obs_dir / filename
        manifest_items.append(
            {
                "observation_file": filename,
                "relative_path": f"observations/{filename}",
                "modality": modality,
                "provenance_classification": provenance,
                "notes": notes,
                "content_hash": sha256_file(fpath),
            }
        )

    # 12 clear synthetic nameplates
    for idx in range(12):
        asset = assets[idx]
        fname = f"obs_{idx + 1:02d}_nameplate.png"
        _make_nameplate_image(
            [
                f"TAG: {asset['tag_number']}",
                f"MFR: {asset['manufacturer']}",
                f"MODEL: {asset['model_number']}",
                f"SERIAL: {asset['serial_number']}",
                f"CATEGORY: {asset['category']}",
            ],
            obs_dir / fname,
        )
        record(fname, "image", "programmatically_rendered_synthetic", "Clear synthetic nameplate")

    # 6 QR location markers
    for idx in range(6):
        loc = locations[idx * 2]
        fname = f"obs_{13 + idx:02d}_qr_location.png"
        payload = json.dumps({"project_id": "PROJECT-APEX", "location_id": loc["location_id"], "marker": loc["marker_code"]})
        _make_qr_image(payload, f"SITE MARKER: {loc['marker_code']}", obs_dir / fname)
        record(fname, "qr", "programmatically_rendered_synthetic", "Functional QR location marker")

    # 4 QR asset tags
    for idx in range(4):
        asset = assets[idx]
        fname = f"obs_{19 + idx:02d}_qr_asset.png"
        payload = json.dumps({"project_id": "PROJECT-APEX", "tag_number": asset["tag_number"], "model": asset["model_number"]})
        _make_qr_image(payload, f"ASSET TAG: {asset['tag_number']}", obs_dir / fname)
        record(fname, "qr", "programmatically_rendered_synthetic", "Functional QR asset tag")

    # 4 delivery / packaging labels
    for idx in range(4):
        asset = assets[idx + 12]
        fname = f"obs_{23 + idx:02d}_delivery_label.png"
        _make_nameplate_image(
            [
                "SYNTHETIC PACKAGING / DELIVERY LABEL",
                f"PO LINE: {asset['po_line_id']}",
                f"TAG: {asset['tag_number']} | MODEL: {asset['model_number']}",
                f"QTY: 1 UNIT | DEST: {asset['planned_location_id']}",
            ],
            obs_dir / fname,
            bg=(248, 243, 226),
        )
        record(fname, "image", "programmatically_rendered_synthetic", "Synthetic delivery packaging label")

    # 6 augmented observations (blur, rotate, partial crop, low-light, conflicting ID, low-res)
    base_img = _make_nameplate_image(
        [
            f"TAG: {assets[0]['tag_number']}",
            f"MFR: {assets[0]['manufacturer']}",
            f"MODEL: {assets[0]['model_number']}",
            f"SERIAL: {assets[0]['serial_number']}",
        ],
        obs_dir / "obs_27_blurred.png",
    )
    base_img.filter(ImageFilter.GaussianBlur(radius=3.2)).save(obs_dir / "obs_27_blurred.png")
    record("obs_27_blurred.png", "image", "augmented_synthetic", "Gaussian blur augmentation (radius=3.2)")

    rotated = base_img.rotate(17, expand=True, fillcolor=(20, 24, 34))
    rotated.save(obs_dir / "obs_28_rotated.png")
    record("obs_28_rotated.png", "image", "augmented_synthetic", "Rotated 17 degrees augmentation")

    partial = base_img.crop((0, 0, 310, 175))
    partial.save(obs_dir / "obs_29_partial.png")
    record("obs_29_partial.png", "image", "augmented_synthetic", "Partial cropped nameplate (serial obscured)")

    dark = ImageEnhance.Brightness(base_img).enhance(0.32).resize((280, 140))
    dark.save(obs_dir / "obs_30_lowlight_lowres.png")
    record("obs_30_lowlight_lowres.png", "image", "augmented_synthetic", "Low-light + low-resolution augmentation")

    # Conflicting identifier label (wrong model / wrong serial on tag)
    _make_nameplate_image(
        [
            f"TAG: {assets[1]['tag_number']}",
            f"MFR: {assets[1]['manufacturer']}",
            "MODEL: SYNTH-AHU-999-MISMATCH",
            "SERIAL: SN-UNKNOWN-000",
        ],
        obs_dir / "obs_31_label_variant_a.png",
    )
    record("obs_31_label_variant_a.png", "image", "programmatically_rendered_synthetic", "Synthetic nameplate variant A")

    # Wrong voltage / spec variant
    _make_nameplate_image(
        [
            f"TAG: {assets[6]['tag_number']}",
            f"MFR: {assets[6]['manufacturer']}",
            f"MODEL: {assets[6]['model_number']}",
            "RATING: 208V 3-PHASE (VARIANT)",
        ],
        obs_dir / "obs_32_label_variant_b.png",
    )
    record("obs_32_label_variant_b.png", "image", "programmatically_rendered_synthetic", "Synthetic nameplate variant B")

    rng.shuffle(manifest_items)
    manifest_items.sort(key=lambda x: x["observation_file"])
    (obs_dir / "observations_manifest.json").write_text(
        json.dumps({"synthetic_notice": SYNTHETIC_NOTICE, "count": len(manifest_items), "observations": manifest_items}, indent=2),
        encoding="utf-8",
    )
    return manifest_items


def build_project_apex(root: Path, rng: random.Random) -> dict[str, Any]:
    """Generate the complete Project APEX dataset and source documents."""
    proj_dir = root / "project_apex"
    docs_dir = proj_dir / "documents"
    plans_dir = proj_dir / "floorplans"
    obs_dir = proj_dir / "observations"

    project = {
        "schema_version": "1.0.0",
        "project_id": "PROJECT-APEX",
        "name": "Project APEX — Synthetic Data Center Campus",
        "facility_type": "Hyperscale Data Center (Synthetic)",
        "location_summary": "Synthetic Campus Block 1, Floors 1-4 (12 Installation Zones)",
        "is_synthetic": True,
        "provenance_note": SYNTHETIC_NOTICE,
    }

    locations = [
        {"location_id": "LOC-F1-RECV", "floor": "Floor 1", "room": "Receiving Bay", "zone": "Logistics & Receiving", "marker_code": "QR-APEX-F1-RECV", "location_type": "receiving", "parent_location_id": "LOC-F1", "adjacent_location_ids": ["LOC-F1-STOR"]},
        {"location_id": "LOC-F1-STOR", "floor": "Floor 1", "room": "Equipment Storage", "zone": "Warehouse West", "marker_code": "QR-APEX-F1-STOR", "location_type": "storage", "parent_location_id": "LOC-F1", "adjacent_location_ids": ["LOC-F1-RECV", "LOC-F1-STAGE"]},
        {"location_id": "LOC-F1-STAGE", "floor": "Floor 1", "room": "Material Staging", "zone": "Rigging Lift Zone", "marker_code": "QR-APEX-F1-STAGE", "location_type": "staging", "parent_location_id": "LOC-F1", "adjacent_location_ids": ["LOC-F1-STOR"]},
        {"location_id": "LOC-F2-HALL-A", "floor": "Floor 2", "room": "Data Hall A", "zone": "Server Rack Zone 1", "marker_code": "QR-APEX-F2-HALLA", "location_type": "installation_zone", "parent_location_id": "LOC-F2", "adjacent_location_ids": ["LOC-F2-COOL", "LOC-F2-MECH"]},
        {"location_id": "LOC-F2-COOL", "floor": "Floor 2", "room": "Cooling Corridor", "zone": "CRAH Gallery", "marker_code": "QR-APEX-F2-COOL", "location_type": "installation_zone", "parent_location_id": "LOC-F2", "adjacent_location_ids": ["LOC-F2-HALL-A"]},
        {"location_id": "LOC-F2-MECH", "floor": "Floor 2", "room": "Mechanical Support Room", "zone": "Aux Support", "marker_code": "QR-APEX-F2-MECH", "location_type": "installation_zone", "parent_location_id": "LOC-F2", "adjacent_location_ids": ["LOC-F2-HALL-A"]},
        {"location_id": "LOC-F3-UPS", "floor": "Floor 3", "room": "UPS Room", "zone": "Battery & UPS Bay", "marker_code": "QR-APEX-F3-UPS", "location_type": "installation_zone", "parent_location_id": "LOC-F3", "adjacent_location_ids": ["LOC-F3-SWGR"]},
        {"location_id": "LOC-F3-SWGR", "floor": "Floor 3", "room": "Switchgear Room", "zone": "MV/LV Switchgear", "marker_code": "QR-APEX-F3-SWGR", "location_type": "installation_zone", "parent_location_id": "LOC-F3", "adjacent_location_ids": ["LOC-F3-UPS", "LOC-F3-DIST"]},
        {"location_id": "LOC-F3-DIST", "floor": "Floor 3", "room": "Electrical Distribution", "zone": "PDU & Panel Bay", "marker_code": "QR-APEX-F3-DIST", "location_type": "installation_zone", "parent_location_id": "LOC-F3", "adjacent_location_ids": ["LOC-F3-SWGR"]},
        {"location_id": "LOC-F4-PR-B", "floor": "Floor 4", "room": "Plant Room B", "zone": "Chiller Plant", "marker_code": "QR-APEX-F4-PRB", "location_type": "installation_zone", "parent_location_id": "LOC-F4", "adjacent_location_ids": ["LOC-F4-PUMP", "LOC-F4-COOL"]},
        {"location_id": "LOC-F4-PUMP", "floor": "Floor 4", "room": "Pump Room", "zone": "Primary Chilled Water", "marker_code": "QR-APEX-F4-PUMP", "location_type": "installation_zone", "parent_location_id": "LOC-F4", "adjacent_location_ids": ["LOC-F4-PR-B"]},
        {"location_id": "LOC-F4-COOL", "floor": "Floor 4", "room": "Cooling Infrastructure", "zone": "Heat Rejection Deck", "marker_code": "QR-APEX-F4-COOL", "location_type": "installation_zone", "parent_location_id": "LOC-F4", "adjacent_location_ids": ["LOC-F4-PR-B"]},
    ]
    for loc in locations:
        loc["schema_version"] = "1.0.0"
        loc["project_id"] = "PROJECT-APEX"
        loc["building"] = "Data Hall 1"

    # Category templates (no irrelevant electrical attributes on server racks)
    categories = [
        ("Chiller", "Synthetic Thermal Systems Ltd.", "SYNTH-CHX-1200", "LOC-F4-PR-B", {"cooling_capacity_kw": 1200, "voltage_v": 480, "phase": 3, "refrigerant": "SYNTH-R1", "weight_kg": 6400}),
        ("CRAH", "Synthetic Airflow Corp.", "SYNTH-AHU-450", "LOC-F2-COOL", {"airflow_cfm": 24000, "cooling_capacity_kw": 450, "voltage_v": 480, "phase": 3, "weight_kg": 1850}),
        ("Centrifugal Pump", "Synthetic HydroFlow Inc.", "SYNTH-PMP-180", "LOC-F4-PUMP", {"flow_rate_gpm": 1800, "head_ft": 95, "motor_power_kw": 75, "voltage_v": 480, "weight_kg": 920}),
        ("Switchgear", "Synthetic Power Grid Co.", "SYNTH-SWG-4000", "LOC-F3-SWGR", {"voltage_v": 480, "current_rating_a": 4000, "interrupt_kaic": 65, "phase": 3, "weight_kg": 3200}),
        ("UPS", "Synthetic VoltGuard Ltd.", "SYNTH-UPS-750", "LOC-F3-UPS", {"power_rating_kva": 750, "voltage_v": 480, "autonomy_min": 15, "phase": 3, "weight_kg": 2900}),
        ("Transformer", "Synthetic CoreMag Corp.", "SYNTH-TRF-2500", "LOC-F3-DIST", {"power_rating_kva": 2500, "primary_voltage_v": 13800, "secondary_voltage_v": 480, "impedance_pct": 5.75, "weight_kg": 4800}),
        ("Server Rack", "Synthetic Rackworks Inc.", "SYNTH-RCK-42U", "LOC-F2-HALL-A", {"rack_units": 42, "max_power_density_kw": 25, "dimensions_mm": "600x1200x2000", "weight_kg": 145}),
        ("Distribution Cabinet", "Synthetic BusBar Systems", "SYNTH-PDU-400", "LOC-F3-DIST", {"voltage_v": 480, "current_rating_a": 400, "breaker_count": 42, "phase": 3, "weight_kg": 610}),
    ]

    # 20 specifications
    specifications: list[dict[str, Any]] = []
    for idx in range(20):
        cat_name, _, _, _, attrs = categories[idx % len(categories)]
        rev = "Rev B" if idx % 3 == 0 else ("Rev A" if idx % 3 == 1 else "Rev C")
        spec_id = "SPEC-CH-REV-B" if idx == 0 else ("SPEC-CRAH-REV-A" if idx == 1 else f"SPEC-APEX-{idx + 1:02d}")
        specifications.append(
            {
                "schema_version": "1.0.0",
                "spec_id": spec_id,
                "project_id": "PROJECT-APEX",
                "title": f"Synthetic {cat_name} Specification #{idx + 1}",
                "revision": rev,
                "approved_date": f"2026-10-{(idx % 20) + 1:02d}",
                "is_synthetic": True,
                "attributes": attrs,
            }
        )

    # 10 Purchase Orders with 50 lines
    purchase_orders: list[dict[str, Any]] = []
    all_po_lines: list[dict[str, Any]] = []
    for po_idx in range(10):
        po_id = f"PO-SYNTH-{po_idx + 1:03d}"
        po_num = f"SYNTH-PO-2026-{po_idx + 1:03d}"
        lines = []
        for l_idx in range(5):
            global_line = po_idx * 5 + l_idx + 1
            cat_name, vendor, model, _, _ = categories[(global_line - 1) % len(categories)]
            line_obj = {
                "schema_version": "1.0.0",
                "line_id": f"PO-LINE-{global_line:03d}",
                "po_id": po_id,
                "item_description": f"Synthetic {cat_name} Unit (Line {global_line})",
                "expected_model_number": model,
                "ordered_quantity": 1,
                "unit": "each",
            }
            lines.append(line_obj)
            all_po_lines.append(line_obj)
        purchase_orders.append(
            {
                "schema_version": "1.0.0",
                "po_id": po_id,
                "project_id": "PROJECT-APEX",
                "po_number": po_num,
                "vendor_name": categories[po_idx % len(categories)][1],
                "issued_date": f"2026-09-{(po_idx % 20) + 10:02d}",
                "status": "PARTIALLY_DELIVERED" if po_idx < 6 else "OPEN",
                "is_synthetic": True,
                "lines": lines,
            }
        )

    # 30 equipment assets (preserving APEX-CH-401 & APEX-CRAH-301)
    assets: list[dict[str, Any]] = []
    for idx in range(30):
        cat_name, vendor, model, loc_id, attrs = categories[idx % len(categories)]
        if idx == 0:
            tag = "APEX-CH-401"
            asset_id = "ASSET-APEX-CH-401"
            spec_id = "SPEC-CH-REV-B"
        elif idx == 1:
            tag = "APEX-CRAH-301"
            asset_id = "ASSET-APEX-CRAH-301"
            spec_id = "SPEC-CRAH-REV-A"
        else:
            prefix = cat_name.upper().replace(" ", "")[:4]
            tag = f"APEX-{prefix}-{100 + idx}"
            asset_id = f"ASSET-{tag}"
            spec_id = specifications[idx % len(specifications)]["spec_id"]

        last_loc = loc_id if idx < 18 else ("LOC-F1-STAGE" if idx < 25 else "LOC-F1-STOR")
        assets.append(
            {
                "schema_version": "1.0.0",
                "asset_id": asset_id,
                "project_id": "PROJECT-APEX",
                "tag_number": tag,
                "name": f"Synthetic {cat_name} Unit {tag}",
                "category": cat_name,
                "manufacturer": vendor,
                "model_number": model,
                "serial_number": f"SN-SYNTH-{401 + idx}-{9000 + idx}",
                "planned_location_id": loc_id,
                "last_known_location_id": last_loc,
                "spec_id": spec_id,
                "po_line_id": f"PO-LINE-{idx + 1:03d}",
                "status": "STAGED" if idx >= 18 else "DELIVERED_TO_ZONE",
                "attributes": attrs,
                "is_synthetic": True,
            }
        )

    # 30 delivery records
    deliveries: list[dict[str, Any]] = []
    base_dt = datetime(2026, 11, 1, 8, 30, tzinfo=UTC)
    for idx in range(30):
        asset = assets[idx]
        line = all_po_lines[idx]
        rec_loc = "LOC-F1-RECV" if idx % 3 == 0 else asset["last_known_location_id"]
        deliveries.append(
            {
                "schema_version": "1.0.0",
                "delivery_id": f"DEL-2026-{idx + 1:03d}",
                "project_id": "PROJECT-APEX",
                "po_id": line["po_id"],
                "po_line_id": line["line_id"],
                "received_quantity": 1 if idx != 14 else 0,
                "received_at": (base_dt + timedelta(days=idx)).isoformat(),
                "received_location_id": rec_loc,
                "condition_notes": "Synthetic gate check passed" if idx != 14 else "Short delivery noted at gate",
                "is_synthetic": True,
            }
        )

    # 40 schedule activities (strictly acyclic DAG)
    schedule_activities: list[dict[str, Any]] = []
    for idx in range(40):
        asset = assets[idx % len(assets)]
        act_id = "ACT-RIG-CH401" if idx == 0 else ("ACT-ELEC-CH401" if idx == 1 else f"ACT-APEX-{idx + 1:03d}")
        pred = []
        if idx == 1:
            pred = ["ACT-RIG-CH401"]
        elif idx >= 2 and idx % 2 == 1:
            pred = [schedule_activities[idx - 1]["activity_id"]]
        schedule_activities.append(
            {
                "schema_version": "1.0.0",
                "activity_id": act_id,
                "project_id": "PROJECT-APEX",
                "name": f"{'Rig & Set' if idx % 2 == 0 else 'Commission & Terminate'} {asset['tag_number']}",
                "location_id": asset["planned_location_id"],
                "asset_ids": [asset["asset_id"]],
                "predecessor_ids": pred,
                "successor_ids": [],
                "planned_start": f"2026-12-{(idx % 20) + 1:02d}",
                "planned_end": f"2026-12-{(idx % 20) + 3:02d}",
                "status": "READY_FOR_VERIFICATION" if idx % 2 == 0 else "NOT_STARTED",
            }
        )
    # Populate successor_ids from predecessor_ids
    act_map = {a["activity_id"]: a for a in schedule_activities}
    for act in schedule_activities:
        for p in act["predecessor_ids"]:
            act_map[p]["successor_ids"].append(act["activity_id"])

    # Generate source documents (PDFs + CSVs + SVGs)
    po_csv_path = docs_dir / "purchase_orders.csv"
    write_csv(
        po_csv_path,
        ["line_id", "po_id", "item_description", "expected_model_number", "ordered_quantity", "unit"],
        [{k: v for k, v in ln.items() if k != "schema_version"} for ln in all_po_lines],
    )
    del_csv_path = docs_dir / "deliveries.csv"
    write_csv(
        del_csv_path,
        ["delivery_id", "po_id", "po_line_id", "received_quantity", "received_at", "received_location_id", "condition_notes"],
        [{k: v for k, v in d.items() if k not in ("schema_version", "project_id", "is_synthetic")} for d in deliveries],
    )
    sched_csv_path = docs_dir / "schedule_activities.csv"
    write_csv(
        sched_csv_path,
        ["activity_id", "name", "location_id", "asset_ids", "predecessor_ids", "planned_start", "planned_end", "status"],
        [
            {
                "activity_id": a["activity_id"],
                "name": a["name"],
                "location_id": a["location_id"],
                "asset_ids": ";".join(a["asset_ids"]),
                "predecessor_ids": ";".join(a["predecessor_ids"]),
                "planned_start": a["planned_start"],
                "planned_end": a["planned_end"],
                "status": a["status"],
            }
            for a in schedule_activities
        ],
    )

    # Multi-page PDFs
    po_pdf = docs_dir / "purchase_orders_ledger.pdf"
    po_lines_txt = [f"{ln['line_id']} | {ln['po_id']} | {ln['expected_model_number']} | qty={ln['ordered_quantity']} | {ln['item_description']}" for ln in all_po_lines]
    write_multipage_pdf(po_pdf, "Project APEX Purchase Order Ledger", "DWG-APEX-PO-001", "Rev B", [po_lines_txt[:25], po_lines_txt[25:]])

    spec_pdf = docs_dir / "equipment_specifications.pdf"
    spec_lines_txt = [f"{s['spec_id']} | {s['revision']} | {s['title']} | {json.dumps(s['attributes'])}" for s in specifications]
    write_multipage_pdf(spec_pdf, "Project APEX Approved Equipment Specifications", "DWG-APEX-SPEC-002", "Rev B", [spec_lines_txt])

    inst_pdf = docs_dir / "installation_plan.pdf"
    inst_lines_txt = [f"{a['tag_number']} | {a['category']} | {a['model_number']} | PLANNED={a['planned_location_id']} | SPEC={a['spec_id']}" for a in assets]
    write_multipage_pdf(inst_pdf, "Project APEX Equipment Installation Plan", "DWG-APEX-M-004", "Rev B", [inst_lines_txt])

    rev_pdf = docs_dir / "revision_history.pdf"
    write_multipage_pdf(
        rev_pdf,
        "Project APEX Document Revision History",
        "DWG-APEX-REV-005",
        "Rev B",
        [
            [
                "DOC-MECH-004 | Rev A | 2026-09-01 | SUPERSEDED | Initial placement in Plant Room A",
                "DOC-MECH-004 | Rev B | 2026-10-05 | ISSUED_FOR_CONSTRUCTION | Relocated APEX-CH-401 to LOC-F4-PR-B",
                "DOC-SPEC-002 | Rev A | 2026-09-15 | SUPERSEDED | Initial 400V draft spec",
                "DOC-SPEC-002 | Rev B | 2026-10-05 | ISSUED_FOR_CONSTRUCTION | Updated to 480V 3-Phase",
                "DOC-ELEC-009 | Rev C | 2026-11-20 | DRAFT_UNAPPROVED | Pending engineer review for UPS bay",
            ]
        ],
    )

    # 4 SVG floor plans
    floor_groups = [
        ("Floor 1", "floor_1_logistics.svg"),
        ("Floor 2", "floor_2_data_hall.svg"),
        ("Floor 3", "floor_3_electrical.svg"),
        ("Floor 4", "floor_4_mechanical.svg"),
    ]
    for floor_label, svg_name in floor_groups:
        fl_zones = [z for z in locations if z["floor"] == floor_label]
        render_svg_floor_plan(plans_dir / svg_name, "Project APEX", floor_label, fl_zones, assets)

    documents = [
        {
            "schema_version": "1.0.0",
            "document_id": "DOC-MECH-004",
            "project_id": "PROJECT-APEX",
            "doc_number": "DWG-APEX-M-004",
            "title": "Equipment Installation Plan (Synthetic)",
            "doc_type": "installation_plan",
            "current_revision": "Rev B",
            "is_synthetic": True,
            "revisions": [
                {"schema_version": "1.0.0", "revision": "Rev A", "issued_date": "2026-09-01", "status": "SUPERSEDED", "summary": "Initial placement in Floor 3 Plant Room A (superseded).", "content_hash": sha256_text("DOC-MECH-004-RevA")},
                {"schema_version": "1.0.0", "revision": "Rev B", "issued_date": "2026-10-05", "status": "ISSUED_FOR_CONSTRUCTION", "summary": "Updated placement across Floors 2-4 including APEX-CH-401 in LOC-F4-PR-B.", "content_hash": sha256_file(inst_pdf)},
            ],
        },
        {
            "schema_version": "1.0.0",
            "document_id": "DOC-PO-001",
            "project_id": "PROJECT-APEX",
            "doc_number": "DWG-APEX-PO-001",
            "title": "Purchase Order Ledger (Synthetic)",
            "doc_type": "purchase_order_ledger",
            "current_revision": "Rev B",
            "is_synthetic": True,
            "revisions": [
                {"schema_version": "1.0.0", "revision": "Rev B", "issued_date": "2026-10-01", "status": "APPROVED", "summary": "50 PO lines across 10 synthetic orders.", "content_hash": sha256_file(po_pdf)},
            ],
        },
        {
            "schema_version": "1.0.0",
            "document_id": "DOC-SPEC-002",
            "project_id": "PROJECT-APEX",
            "doc_number": "DWG-APEX-SPEC-002",
            "title": "Approved Equipment Specifications (Synthetic)",
            "doc_type": "specification",
            "current_revision": "Rev B",
            "is_synthetic": True,
            "revisions": [
                {"schema_version": "1.0.0", "revision": "Rev A", "issued_date": "2026-09-15", "status": "SUPERSEDED", "summary": "Draft 400V spec.", "content_hash": sha256_text("DOC-SPEC-002-RevA")},
                {"schema_version": "1.0.0", "revision": "Rev B", "issued_date": "2026-10-05", "status": "ISSUED_FOR_CONSTRUCTION", "summary": "Approved 480V 3-phase specs.", "content_hash": sha256_file(spec_pdf)},
            ],
        },
        {
            "schema_version": "1.0.0",
            "document_id": "DOC-ELEC-009",
            "project_id": "PROJECT-APEX",
            "doc_number": "DWG-APEX-E-009",
            "title": "Electrical UPS Bay Addendum (Synthetic)",
            "doc_type": "electrical_plan",
            "current_revision": "Rev C",
            "is_synthetic": True,
            "revisions": [
                {"schema_version": "1.0.0", "revision": "Rev C", "issued_date": "2026-11-20", "status": "DRAFT_UNAPPROVED", "summary": "Unapproved draft revision for UPS bay.", "content_hash": sha256_file(rev_pdf)},
            ],
        },
    ]

    # Evidence Registry linking records to actual files
    po_hash = sha256_file(po_csv_path)
    del_hash = sha256_file(del_csv_path)
    sched_hash = sha256_file(sched_csv_path)
    inst_hash = sha256_file(inst_pdf)
    spec_hash = sha256_file(spec_pdf)

    evidence_registry: list[dict[str, Any]] = []
    for idx, asset in enumerate(assets):
        evidence_registry.append(
            {
                "schema_version": "1.0.0",
                "source_id": f"EV-ASSET-{asset['tag_number']}",
                "document_id": "DOC-MECH-004",
                "document_type": "installation_plan",
                "relative_path": "documents/installation_plan.pdf",
                "page_number": 1,
                "record_key": asset["asset_id"],
                "excerpt": f"{asset['tag_number']} | {asset['category']} | {asset['model_number']} | PLANNED={asset['planned_location_id']}",
                "document_revision": "Rev B",
                "timestamp": "2026-10-05T00:00:00Z",
                "content_hash": inst_hash,
                "classification": "synthetic",
            }
        )
        evidence_registry.append(
            {
                "schema_version": "1.0.0",
                "source_id": f"EV-PO-{asset['po_line_id']}",
                "document_id": "DOC-PO-001",
                "document_type": "purchase_order_csv",
                "relative_path": "documents/purchase_orders.csv",
                "page_number": None,
                "record_key": f"row:{idx + 1}:{asset['po_line_id']}",
                "excerpt": f"{asset['po_line_id']} expected_model={asset['model_number']}",
                "document_revision": "Rev B",
                "timestamp": "2026-10-01T00:00:00Z",
                "content_hash": po_hash,
                "classification": "synthetic",
            }
        )

    for idx, d in enumerate(deliveries):
        evidence_registry.append(
            {
                "schema_version": "1.0.0",
                "source_id": f"EV-DEL-{d['delivery_id']}",
                "document_id": "DOC-DEL-001",
                "document_type": "delivery_csv",
                "relative_path": "documents/deliveries.csv",
                "page_number": None,
                "record_key": f"row:{idx + 1}:{d['delivery_id']}",
                "excerpt": f"{d['delivery_id']} qty={d['received_quantity']} loc={d['received_location_id']}",
                "document_revision": "Rev A",
                "timestamp": d["received_at"],
                "content_hash": del_hash,
                "classification": "synthetic",
            }
        )

    for idx, act in enumerate(schedule_activities):
        evidence_registry.append(
            {
                "schema_version": "1.0.0",
                "source_id": f"EV-ACT-{act['activity_id']}",
                "document_id": "DOC-SCHED-001",
                "document_type": "schedule_csv",
                "relative_path": "documents/schedule_activities.csv",
                "page_number": None,
                "record_key": f"row:{idx + 1}:{act['activity_id']}",
                "excerpt": f"{act['activity_id']} | {act['name']} | status={act['status']}",
                "document_revision": "Rev A",
                "timestamp": "2026-11-01T00:00:00Z",
                "content_hash": sched_hash,
                "classification": "synthetic",
            }
        )

    for spec in specifications:
        evidence_registry.append(
            {
                "schema_version": "1.0.0",
                "source_id": f"EV-SPEC-{spec['spec_id']}",
                "document_id": "DOC-SPEC-002",
                "document_type": "specification",
                "relative_path": "documents/equipment_specifications.pdf",
                "page_number": 1,
                "record_key": spec["spec_id"],
                "excerpt": f"{spec['spec_id']} | {spec['revision']} | {spec['title']}",
                "document_revision": spec["revision"],
                "timestamp": f"{spec['approved_date']}T00:00:00Z",
                "content_hash": spec_hash,
                "classification": "synthetic",
            }
        )

    # Observations
    obs_manifest = generate_apex_observations(obs_dir, assets, locations, rng)

    bundle = {
        "schema_version": "1.0.0",
        "project": project,
        "locations": locations,
        "assets": assets,
        "purchase_orders": purchase_orders,
        "specifications": specifications,
        "documents": documents,
        "deliveries": deliveries,
        "schedule_activities": schedule_activities,
        "evidence_registry": evidence_registry,
    }
    (proj_dir / "project_context.json").write_text(json.dumps(bundle, indent=2), encoding="utf-8")
    return {"bundle": bundle, "observations": obs_manifest}


def build_second_project(root: Path) -> dict[str, Any]:
    """Generate a second independent synthetic project (PROJECT-MERIDIAN)."""
    proj_dir = root / "project_meridian"
    docs_dir = proj_dir / "documents"
    plans_dir = proj_dir / "floorplans"

    project = {
        "schema_version": "1.0.0",
        "project_id": "PROJECT-MERIDIAN",
        "name": "Project MERIDIAN — Synthetic Regional Hospital Wing",
        "facility_type": "Critical Healthcare Facility (Synthetic)",
        "location_summary": "Synthetic Meridian Campus, Floors 1-2",
        "is_synthetic": True,
        "provenance_note": SYNTHETIC_NOTICE,
    }
    locations = [
        {"schema_version": "1.0.0", "location_id": "MER-F1-RECV", "project_id": "PROJECT-MERIDIAN", "building": "Wing B", "floor": "Floor 1", "room": "Loading Dock", "zone": "Receiving", "marker_code": "QR-MER-F1-RECV", "location_type": "receiving", "parent_location_id": "MER-F1", "adjacent_location_ids": ["MER-F1-MECH"]},
        {"schema_version": "1.0.0", "location_id": "MER-F1-MECH", "project_id": "PROJECT-MERIDIAN", "building": "Wing B", "floor": "Floor 1", "room": "Central Plant", "zone": "Boiler & Pump Bay", "marker_code": "QR-MER-F1-MECH", "location_type": "installation_zone", "parent_location_id": "MER-F1", "adjacent_location_ids": ["MER-F1-RECV"]},
        {"schema_version": "1.0.0", "location_id": "MER-F2-ELEC", "project_id": "PROJECT-MERIDIAN", "building": "Wing B", "floor": "Floor 2", "room": "Essential Power Room", "zone": "UPS & Transfer", "marker_code": "QR-MER-F2-ELEC", "location_type": "installation_zone", "parent_location_id": "MER-F2", "adjacent_location_ids": ["MER-F2-AHU"]},
        {"schema_version": "1.0.0", "location_id": "MER-F2-AHU", "project_id": "PROJECT-MERIDIAN", "building": "Wing B", "floor": "Floor 2", "room": "Air Handling Penthouse", "zone": "Surgical HVAC", "marker_code": "QR-MER-F2-AHU", "location_type": "installation_zone", "parent_location_id": "MER-F2", "adjacent_location_ids": ["MER-F2-ELEC"]},
    ]
    specs = [
        {"schema_version": "1.0.0", "spec_id": "SPEC-MER-PUMP", "project_id": "PROJECT-MERIDIAN", "title": "Synthetic Medical Chilled Water Pump", "revision": "Rev A", "approved_date": "2026-10-10", "is_synthetic": True, "attributes": {"flow_rate_gpm": 950, "voltage_v": 480}},
        {"schema_version": "1.0.0", "spec_id": "SPEC-MER-UPS", "project_id": "PROJECT-MERIDIAN", "title": "Synthetic Essential Power UPS", "revision": "Rev A", "approved_date": "2026-10-12", "is_synthetic": True, "attributes": {"power_rating_kva": 500, "voltage_v": 480}},
    ]
    pos = [
        {
            "schema_version": "1.0.0",
            "po_id": "PO-MER-001",
            "project_id": "PROJECT-MERIDIAN",
            "po_number": "SYNTH-MER-PO-001",
            "vendor_name": "Synthetic Healthcare MEP Ltd.",
            "issued_date": "2026-09-25",
            "status": "DELIVERED",
            "is_synthetic": True,
            "lines": [
                {"schema_version": "1.0.0", "line_id": "MER-LINE-001", "po_id": "PO-MER-001", "item_description": "Synthetic Hospital Pump", "expected_model_number": "SYNTH-HPMP-950", "ordered_quantity": 2, "unit": "each"},
                {"schema_version": "1.0.0", "line_id": "MER-LINE-002", "po_id": "PO-MER-001", "item_description": "Synthetic Hospital UPS", "expected_model_number": "SYNTH-HUPS-500", "ordered_quantity": 2, "unit": "each"},
            ],
        }
    ]
    assets = [
        {"schema_version": "1.0.0", "asset_id": "ASSET-MER-PMP-01", "project_id": "PROJECT-MERIDIAN", "tag_number": "MER-PMP-01", "name": "Synthetic Hospital Pump 01", "category": "Centrifugal Pump", "manufacturer": "Synthetic Healthcare MEP Ltd.", "model_number": "SYNTH-HPMP-950", "serial_number": "SN-MER-001", "planned_location_id": "MER-F1-MECH", "last_known_location_id": "MER-F1-MECH", "spec_id": "SPEC-MER-PUMP", "po_line_id": "MER-LINE-001", "status": "DELIVERED_TO_ZONE", "attributes": {"flow_rate_gpm": 950, "voltage_v": 480}, "is_synthetic": True},
        {"schema_version": "1.0.0", "asset_id": "ASSET-MER-UPS-01", "project_id": "PROJECT-MERIDIAN", "tag_number": "MER-UPS-01", "name": "Synthetic Essential UPS 01", "category": "UPS", "manufacturer": "Synthetic Healthcare MEP Ltd.", "model_number": "SYNTH-HUPS-500", "serial_number": "SN-MER-002", "planned_location_id": "MER-F2-ELEC", "last_known_location_id": "MER-F1-RECV", "spec_id": "SPEC-MER-UPS", "po_line_id": "MER-LINE-002", "status": "STAGED", "attributes": {"power_rating_kva": 500, "voltage_v": 480}, "is_synthetic": True},
    ]
    deliveries = [
        {"schema_version": "1.0.0", "delivery_id": "DEL-MER-001", "project_id": "PROJECT-MERIDIAN", "po_id": "PO-MER-001", "po_line_id": "MER-LINE-001", "received_quantity": 2, "received_at": "2026-11-05T10:00:00Z", "received_location_id": "MER-F1-MECH", "condition_notes": "Synthetic delivery intact", "is_synthetic": True},
    ]
    activities = [
        {"schema_version": "1.0.0", "activity_id": "ACT-MER-001", "project_id": "PROJECT-MERIDIAN", "name": "Set MER-PMP-01 in Central Plant", "location_id": "MER-F1-MECH", "asset_ids": ["ASSET-MER-PMP-01"], "predecessor_ids": [], "successor_ids": ["ACT-MER-002"], "planned_start": "2026-12-10", "planned_end": "2026-12-12", "status": "READY_FOR_VERIFICATION"},
        {"schema_version": "1.0.0", "activity_id": "ACT-MER-002", "project_id": "PROJECT-MERIDIAN", "name": "Connect MER-UPS-01 Essential Feed", "location_id": "MER-F2-ELEC", "asset_ids": ["ASSET-MER-UPS-01"], "predecessor_ids": ["ACT-MER-001"], "successor_ids": [], "planned_start": "2026-12-13", "planned_end": "2026-12-15", "status": "NOT_STARTED"},
    ]
    inst_pdf = docs_dir / "meridian_installation_plan.pdf"
    write_multipage_pdf(
        inst_pdf,
        "Project MERIDIAN Installation Plan",
        "DWG-MER-001",
        "Rev A",
        [[f"{a['tag_number']} | {a['category']} | {a['model_number']} | PLANNED={a['planned_location_id']}" for a in assets]],
    )
    render_svg_floor_plan(plans_dir / "floor_1_meridian.svg", "Project MERIDIAN", "Floor 1-2", locations, assets)
    documents = [
        {"schema_version": "1.0.0", "document_id": "DOC-MER-001", "project_id": "PROJECT-MERIDIAN", "doc_number": "DWG-MER-001", "title": "Meridian Installation Plan (Synthetic)", "doc_type": "installation_plan", "current_revision": "Rev A", "is_synthetic": True, "revisions": [{"schema_version": "1.0.0", "revision": "Rev A", "issued_date": "2026-10-10", "status": "ISSUED_FOR_CONSTRUCTION", "summary": "Initial Meridian plan", "content_hash": sha256_file(inst_pdf)}]}
    ]
    inst_hash = sha256_file(inst_pdf)
    evidence_registry = [
        {
            "schema_version": "1.0.0",
            "source_id": f"EV-MER-{a['tag_number']}",
            "document_id": "DOC-MER-001",
            "document_type": "installation_plan",
            "relative_path": "documents/meridian_installation_plan.pdf",
            "page_number": 1,
            "record_key": a["asset_id"],
            "excerpt": f"{a['tag_number']} | {a['category']} | {a['model_number']} | PLANNED={a['planned_location_id']}",
            "document_revision": "Rev A",
            "timestamp": "2026-10-10T00:00:00Z",
            "content_hash": inst_hash,
            "classification": "synthetic",
        }
        for a in assets
    ]
    bundle = {
        "schema_version": "1.0.0",
        "project": project,
        "locations": locations,
        "assets": assets,
        "purchase_orders": pos,
        "specifications": specs,
        "documents": documents,
        "deliveries": deliveries,
        "schedule_activities": activities,
        "evidence_registry": evidence_registry,
    }
    (proj_dir / "project_context.json").write_text(json.dumps(bundle, indent=2), encoding="utf-8")
    return bundle


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate reproducible ARGUS Phase 1 datasets.")
    parser.add_argument("--seed", type=int, default=20261206, help="Deterministic RNG seed.")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    sample_root = repo_root / "data" / "sample_projects"
    rng = random.Random(args.seed)

    apex = build_project_apex(sample_root, rng)
    meridian = build_second_project(sample_root)

    # Collect file hashes for manifest
    file_hashes: dict[str, str] = {}
    for p in sorted(sample_root.rglob("*")):
        if p.is_file():
            rel = str(p.relative_to(repo_root))
            file_hashes[rel] = sha256_file(p)

    manifest = {
        "dataset_version": "1.0.0",
        "generation_seed": args.seed,
        "synthetic_classification": "100% synthetic (no real-world commercial vendors or customer data)",
        "public_source_attribution": "None required in Phase 1; all fixtures and images are programmatically generated synthetic data.",
        "projects": {
            "PROJECT-APEX": {
                "assets": len(apex["bundle"]["assets"]),
                "locations": len(apex["bundle"]["locations"]),
                "purchase_orders": len(apex["bundle"]["purchase_orders"]),
                "purchase_order_lines": sum(len(po["lines"]) for po in apex["bundle"]["purchase_orders"]),
                "specifications": len(apex["bundle"]["specifications"]),
                "deliveries": len(apex["bundle"]["deliveries"]),
                "schedule_activities": len(apex["bundle"]["schedule_activities"]),
                "documents": len(apex["bundle"]["documents"]),
                "evidence_registry_entries": len(apex["bundle"]["evidence_registry"]),
                "observation_images": len(apex["observations"]),
            },
            "PROJECT-MERIDIAN": {
                "assets": len(meridian["assets"]),
                "locations": len(meridian["locations"]),
                "purchase_orders": len(meridian["purchase_orders"]),
                "specifications": len(meridian["specifications"]),
                "deliveries": len(meridian["deliveries"]),
                "schedule_activities": len(meridian["schedule_activities"]),
                "documents": len(meridian["documents"]),
                "evidence_registry_entries": len(meridian["evidence_registry"]),
            },
        },
        "splits": {
            "development": "data/evaluation/dev_scenarios.json",
            "evaluation_synthetic": "data/evaluation/eval_scenarios.json",
            "teammate_holdout_template": "data/evaluation/holdout_template.json",
        },
        "file_count": len(file_hashes),
        "file_hashes": file_hashes,
    }
    manifest_path = repo_root / "data" / "DATASET_MANIFEST.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Generated datasets and manifest at {manifest_path} (seed={args.seed}, files={len(file_hashes)})")


if __name__ == "__main__":
    main()
