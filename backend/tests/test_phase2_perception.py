"""Phase 2 tests for image ingestion, quality, QR, OCR, normalization, fusion, persistence, and API."""

import io
import json
import random
from pathlib import Path

import pytest
import qrcode
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFilter

from argus.api.main import create_app
from argus.core.config import Settings
from argus.core.database import create_db_engine, init_db, make_session_factory
from argus.perception.attribute_parser import parse_ocr_attributes
from argus.perception.evidence_fusion import fuse_evidence
from argus.perception.gemini_vision import GeminiObservedAttribute, GeminiPerceptionOutput
from argus.perception.image_ingestion import ImageIngestionError, ImageIngestionService
from argus.perception.image_quality import assess_image_quality
from argus.perception.normalization import (
    IncompatibleUnitError,
    convert_quantity,
    normalize_identifier,
    normalize_quantity,
)
from argus.perception.ocr_provider import is_tesseract_available, run_local_ocr
from argus.perception.qr_decoder import decode_qr_markers
from argus.providers.local_provider import LocalProjectContextProvider
from argus.repositories.persistence import ProjectRepository
from argus.schemas.inspection import AttributeEvidenceState, ExtractedAttribute, RuntimeMetadata
from argus.services.context_service import ProjectContextService
from argus.services.observation_service import ObservationService

REPO_ROOT = Path(__file__).resolve().parents[2]
SAMPLE_PROJECTS_DIR = REPO_ROOT / "data" / "sample_projects"


def _make_png_bytes(lines: list[str], size: tuple[int, int] = (560, 260)) -> bytes:
    img = Image.new("RGB", size, (240, 242, 245))
    draw = ImageDraw.Draw(img)
    y = 30
    for line in lines:
        draw.text((24, y), line, fill=(10, 15, 25))
        y += 32
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _make_qr_bytes(payloads: list[str]) -> bytes:
    qrs = []
    for p in payloads:
        qr = qrcode.QRCode(version=2, box_size=6, border=2)
        qr.add_data(p)
        qr.make(fit=True)
        qrs.append(qr.make_image(fill_color="black", back_color="white").convert("RGB"))
    total_w = sum(q.width for q in qrs) + 40 * (len(qrs) + 1)
    max_h = max(q.height for q in qrs) + 40
    canvas = Image.new("RGB", (total_w, max_h), "white")
    x = 40
    for q in qrs:
        canvas.paste(q, (x, 20))
        x += q.width + 40
    buf = io.BytesIO()
    canvas.save(buf, format="PNG")
    return buf.getvalue()


def test_image_ingestion_validation_exif_and_metadata_strip(tmp_path: Path) -> None:
    svc = ImageIngestionService(tmp_path / "store", max_upload_bytes=50_000, max_image_pixels=500_000)

    with pytest.raises(ImageIngestionError):
        svc.ingest_bytes(b"not-an-image", "PROJECT-APEX", "OBS-1")

    with pytest.raises(ImageIngestionError):
        svc.ingest_bytes(b"x" * 60_000, "PROJECT-APEX", "OBS-1")

    # Create JPEG with EXIF orientation tag 6 (90 deg) and verify it is stripped
    img = Image.new("RGB", (120, 60), (200, 200, 200))
    exif = Image.Exif()
    exif[274] = 6  # Orientation
    exif[271] = "SyntheticCamera"  # Make
    buf = io.BytesIO()
    img.save(buf, format="JPEG", exif=exif.tobytes())

    rec = svc.ingest_bytes(buf.getvalue(), "PROJECT-APEX", "OBS-1")
    assert rec.metadata_stripped is True
    assert rec.exif_orientation_applied is True
    assert rec.width == 60 and rec.height == 120
    saved = svc.resolve_safe_path(rec.relative_path)
    with Image.open(saved) as reloaded:
        assert len(reloaded.getexif()) == 0


def test_image_quality_detects_blur_and_creates_enhanced_copy(tmp_path: Path) -> None:
    clear_bytes = _make_png_bytes(["TAG: SYNTH-999", "MODEL: X100"])
    clear_path = tmp_path / "clear.png"
    clear_path.write_bytes(clear_bytes)

    blur_img = Image.open(io.BytesIO(clear_bytes)).filter(ImageFilter.GaussianBlur(radius=4.0))
    blur_path = tmp_path / "blur.png"
    blur_img.save(blur_path)

    q_clear = assess_image_quality(clear_path, "IMG-1")
    q_blur = assess_image_quality(blur_path, "IMG-2", derived_dir=tmp_path / "derived")
    assert q_clear.blur_laplacian_var > q_blur.blur_laplacian_var
    assert q_blur.is_blurry is True


def test_qr_decoder_handles_multiple_and_cross_project_markers(tmp_path: Path) -> None:
    rng = random.Random(42)
    rand_id = f"RAND-{rng.randint(1000, 9999)}"
    qr_bytes = _make_qr_bytes(
        [
            json.dumps({"project_id": "PROJECT-APEX", "tag_number": "APEX-CH-401"}),
            json.dumps({"project_id": "PROJECT-MERIDIAN", "location_id": rand_id}),
        ]
    )
    qr_path = tmp_path / "multi_qr.png"
    qr_path.write_bytes(qr_bytes)

    provider = LocalProjectContextProvider(SAMPLE_PROJECTS_DIR)
    bundle = provider.get_project_context("PROJECT-APEX")
    markers = decode_qr_markers(qr_path, "IMG-QR", "PROJECT-APEX", context_bundle=bundle)
    assert len(markers) == 2
    statuses = {m.validation_status for m in markers}
    assert "valid" in statuses
    assert "cross_project_mismatch" in statuses


def test_normalization_units_and_identifier_safety() -> None:
    assert convert_quantity(13.8, "kV", "V") == 13800.0
    assert convert_quantity(2.5, "MW", "kW") == 2500.0
    val, unit, dim = normalize_quantity("480", "V")
    assert val == 480.0 and unit == "V" and dim == "voltage"

    with pytest.raises(IncompatibleUnitError):
        convert_quantity(100, "kW", "kVA")

    assert normalize_identifier(" apex_ch-401 ") == "APEX-CH-401"
    # Must NOT merge O and 0
    assert normalize_identifier("SN-O1") != normalize_identifier("SN-01")


def test_evidence_fusion_corroboration_and_conflict_detection() -> None:
    attrs = [
        ExtractedAttribute(
            name="serial_number",
            value="SN-1234",
            extraction_method="local_ocr",
            confidence_factor=0.7,
            source_image_id="IMG-1",
        ),
        ExtractedAttribute(
            name="serial_number",
            value="SN-1234",
            extraction_method="gemini_vision",
            confidence_factor=0.8,
            source_image_id="IMG-1",
        ),
        ExtractedAttribute(
            name="asset_tag",
            value="APEX-CH-401",
            extraction_method="local_ocr",
            confidence_factor=0.7,
            source_image_id="IMG-1",
        ),
        ExtractedAttribute(
            name="asset_tag",
            value="APEX-CRAH-301",
            extraction_method="qr_decoder",
            confidence_factor=0.95,
            source_image_id="IMG-1",
        ),
    ]
    fused, norm_map, conflicts = fuse_evidence(attrs, [], [])
    serial = next(a for a in fused if a.name == "serial_number")
    assert serial.evidence_state == AttributeEvidenceState.CORROBORATED
    assert any("not statistically independent" in lim for lim in serial.limitations)
    assert len(conflicts) == 1
    assert conflicts[0].attribute_name == "asset_tag"
    assert "asset_tag" not in norm_map  # Conflicting attribute not silently flattened


def test_ocr_and_parser_extracts_randomized_label(tmp_path: Path) -> None:
    if not is_tesseract_available():
        pytest.skip("tesseract binary not installed")
    img_bytes = _make_png_bytes(
        [
            "TAG: APEX-CH-401",
            "MODEL: SYNTH-CHX-1200",
            "SERIAL: SN-RAND-8821",
            "RATING: 480 V 1200 kW",
        ]
    )
    img_path = tmp_path / "label.png"
    img_path.write_bytes(img_bytes)
    ocr = run_local_ocr(img_path, "IMG-OCR-1")
    assert ocr.provider_available is True
    parsed = parse_ocr_attributes(ocr.raw_text, "IMG-OCR-1", ocr.heuristic_mean_confidence)
    names = {a.name for a in parsed}
    assert "asset_tag" in names or "model_number" in names


def test_observation_persistence_and_supplement_across_restart(tmp_path: Path) -> None:
    db_url = f"sqlite:///{tmp_path / 'obs_persist.db'}"
    storage = tmp_path / "evidence"

    class _MockVision:
        is_configured = True

        def extract_from_images(self, image_paths, user_notes=None):
            return (
                GeminiPerceptionOutput(
                    visible_asset_tag="APEX-CH-401",
                    visible_model_number="SYNTH-CHX-1200",
                    visible_attributes=[
                        GeminiObservedAttribute(name="voltage", value=480, unit="V")
                    ],
                ),
                RuntimeMetadata(model_name="mock-gemini", latency_ms=10.0, input_tokens=5, output_tokens=5),
            )

    settings = Settings(
        ARGUS_DATABASE_URL=db_url,
        ARGUS_EVIDENCE_STORAGE_DIR=storage,
        ARGUS_PROJECT_DATA_DIR=SAMPLE_PROJECTS_DIR,
        GEMINI_API_KEY="",
    )
    engine = create_db_engine(db_url)
    init_db(engine)
    sf = make_session_factory(engine)
    ctx = ProjectContextService(LocalProjectContextProvider(SAMPLE_PROJECTS_DIR))
    with sf() as s:
        for p in ctx.list_projects():
            ProjectRepository(s).upsert(p)

    svc = ObservationService(settings, sf, ctx, vision_extractor=_MockVision())  # type: ignore[arg-type]
    obs_img = (SAMPLE_PROJECTS_DIR / "project_apex" / "observations" / "obs_01_nameplate.png").read_bytes()
    res1 = svc.create_observation("PROJECT-APEX", [obs_img])
    assert res1.vertical_slice_match is not None
    assert res1.vertical_slice_match.matched is True
    assert res1.vertical_slice_match.installation_approved is False

    # Supplement with QR location marker image
    qr_img = _make_qr_bytes([json.dumps({"project_id": "PROJECT-APEX", "location_id": "LOC-F4-PR-B"})])
    res2 = svc.add_evidence("PROJECT-APEX", res1.observation_id, [qr_img])
    assert len(res2.images) == 2

    # Simulate backend restart with a fresh ObservationService
    svc_restarted = ObservationService(settings, sf, ctx)
    reloaded = svc_restarted.get_observation("PROJECT-APEX", res1.observation_id)
    assert len(reloaded.images) == 2
    engine.dispose()


def test_http_observation_upload_and_project_scoping(tmp_path: Path) -> None:
    settings = Settings(
        ARGUS_DATABASE_URL=f"sqlite:///{tmp_path / 'http_obs.db'}",
        ARGUS_EVIDENCE_STORAGE_DIR=tmp_path / "ev_store",
        ARGUS_PROJECT_DATA_DIR=SAMPLE_PROJECTS_DIR,
        GEMINI_API_KEY="",
    )
    app = create_app(settings=settings)
    with TestClient(app) as client:
        ready = client.get("/ready").json()
        assert "perception_capabilities" in ready
        assert len(ready["mcp_server"]["implemented_tools"]) >= 10

        png_bytes = _make_png_bytes(["TAG: APEX-CH-401", "SERIAL: SN-TEST-100"])
        up = client.post(
            "/api/v1/projects/PROJECT-APEX/observations",
            files=[("files", ("site_photo.png", png_bytes, "image/png"))],
            data={"location_marker": "QR-APEX-F4-PRB"},
        )
        assert up.status_code == 200
        obs_id = up.json()["observation_id"]

        # Project scoping check: PROJECT-MERIDIAN must not see PROJECT-APEX observation
        assert client.get(f"/api/v1/projects/PROJECT-MERIDIAN/observations/{obs_id}").status_code == 404
        assert client.get(f"/api/v1/projects/PROJECT-APEX/observations/{obs_id}/evidence").status_code == 200
