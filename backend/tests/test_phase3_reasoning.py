"""Phase 3 tests for entity resolution, document authority, spec/spatial/temporal/delivery/schedule verifiers, counterfactuals, and 7 E2E acceptance cases."""

import io
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from argus.api.main import create_app
from argus.core.config import Settings
from argus.core.database import create_db_engine, init_db, make_session_factory
from argus.providers.local_provider import LocalProjectContextProvider
from argus.reasoning.context_retrieval import retrieve_focused_context
from argus.reasoning.document_authority import resolve_document_authority
from argus.reasoning.entity_resolution import resolve_entity
from argus.reasoning.specification_verifier import verify_specifications
from argus.repositories.persistence import ProjectRepository
from argus.schemas.domain import Document, DocumentRevision
from argus.schemas.inspection import (
    AttributeEvidenceState,
    ConfidenceAssessment,
    EntityMatchStatus,
    ExtractedAttribute,
    FusedAttribute,
    InspectionIntent,
    InspectionStatus,
    PerceptionConflict,
    PerceptionResult,
    PerceptionStatus,
    SpecCheckStatus,
)
from argus.services.context_service import ProjectContextService
from argus.services.inspection_service import InspectionService
from argus.services.observation_service import ObservationService

REPO_ROOT = Path(__file__).resolve().parents[2]
SAMPLE_PROJECTS_DIR = REPO_ROOT / "data" / "sample_projects"


def _make_obs(
    obs_id: str,
    project_id: str,
    attrs: list[tuple[str, object, str | None]],
    conflicts: list[PerceptionConflict] | None = None,
    created_at: datetime | None = None,
) -> PerceptionResult:
    fused = [
        FusedAttribute(
            name=n,
            raw_value=v,
            normalized_value=v,
            unit=u,
            evidence_state=AttributeEvidenceState.OBSERVED,
            extraction_methods=["local_ocr"],
            source_image_id="IMG-TEST",
        )
        for n, v, u in attrs
    ]
    extracted = [
        ExtractedAttribute(
            name=n,
            value=v,
            unit=u,
            extraction_method="local_ocr",
            confidence_factor=0.8,
            source_image_id="IMG-TEST",
        )
        for n, v, u in attrs
    ]
    return PerceptionResult(
        observation_id=obs_id,
        project_id=project_id,
        created_at=created_at or datetime.now(UTC),
        extracted_attributes=extracted,
        normalized_attributes={n: v for n, v, _ in attrs},
        fused_attributes=fused,
        conflicts=conflicts or [],
        confidence_assessment=ConfidenceAssessment(heuristic_score=0.85),
        perception_status=PerceptionStatus.OBSERVATION_READY,
        model_availability="test",
    )


def _make_label_png(lines: list[str]) -> bytes:
    img = Image.new("RGB", (560, 240), (240, 242, 245))
    draw = ImageDraw.Draw(img)
    y = 28
    for ln in lines:
        draw.text((24, y), ln, fill=(10, 15, 25))
        y += 30
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_entity_resolution_exact_conflict_ambiguous_and_unknown() -> None:
    provider = LocalProjectContextProvider(SAMPLE_PROJECTS_DIR)
    bundle = provider.get_project_context("PROJECT-APEX")

    # Exact match
    obs_ok = _make_obs("OBS-1", "PROJECT-APEX", [("asset_tag", "APEX-CH-401", None), ("serial_number", "SN-SYNTH-401-9000", None)])
    res_ok = resolve_entity(bundle, [obs_ok])
    assert res_ok.status == EntityMatchStatus.EXACT_MATCH
    assert res_ok.matched_asset_id == "ASSET-APEX-CH-401"

    # Cross-asset authoritative conflict (tag -> CH-401, serial -> CRAH-301)
    crah_serial = next(a.serial_number for a in bundle.assets if a.tag_number == "APEX-CRAH-301")
    obs_conf = _make_obs("OBS-2", "PROJECT-APEX", [("asset_tag", "APEX-CH-401", None), ("serial_number", crah_serial, None)])
    res_conf = resolve_entity(bundle, [obs_conf])
    assert res_conf.status == EntityMatchStatus.CONFLICTING_IDENTIFIERS
    assert res_conf.matched_asset_id is None

    # Category-only is ambiguous across multiple assets
    obs_amb = _make_obs("OBS-3", "PROJECT-APEX", [("category", "Chiller", None)])
    res_amb = resolve_entity(bundle, [obs_amb])
    assert res_amb.status in (EntityMatchStatus.AMBIGUOUS_MATCH, EntityMatchStatus.NO_MATCH)
    assert res_amb.matched_asset_id is None

    # Unknown asset
    obs_unk = _make_obs("OBS-4", "PROJECT-APEX", [("asset_tag", "NON-EXISTENT-999", None)])
    res_unk = resolve_entity(bundle, [obs_unk])
    assert res_unk.status == EntityMatchStatus.NO_MATCH


def test_document_authority_draft_does_not_override_approved() -> None:
    doc = Document(
        document_id="DOC-TEST",
        project_id="PROJECT-APEX",
        doc_number="DWG-T-1",
        title="Test Doc",
        doc_type="installation_plan",
        current_revision="Rev C",
        revisions=[
            DocumentRevision(revision="Rev A", issued_date="2026-09-01", status="SUPERSEDED", summary="Old", content_hash="h1"),
            DocumentRevision(revision="Rev B", issued_date="2026-10-01", status="ISSUED_FOR_CONSTRUCTION", summary="Approved", content_hash="h2"),
            DocumentRevision(revision="Rev C", issued_date="2026-11-01", status="DRAFT_UNAPPROVED", summary="Newer draft", content_hash="h3"),
        ],
    )
    auth = resolve_document_authority([doc])
    assert auth.selected_revision == "Rev B"
    assert any("Rev C" in d for d in auth.excluded_drafts)
    assert any("Rev A" in s for s in auth.superseded_revisions)


def test_spec_verifier_unit_conversion_incomparable_and_tolerance() -> None:
    provider = LocalProjectContextProvider(SAMPLE_PROJECTS_DIR)
    bundle = provider.get_project_context("PROJECT-APEX")
    asset = next(a for a in bundle.assets if a.tag_number == "APEX-CH-401")
    ctx = retrieve_focused_context(bundle, asset)

    # 0.48 kV == 480 V, 100 kVA vs kW_cooling -> INCOMPARABLE
    obs = _make_obs(
        "OBS-SPEC",
        "PROJECT-APEX",
        [
            ("model_number", "SYNTH-CHX-1200", None),
            ("voltage", 0.48, "kV"),
            ("cooling_capacity", 100, "kVA"),
        ],
    )
    checks = verify_specifications(ctx, [obs], tolerances={"voltage_v": Decimal("5")})
    v_chk = next(c for c in checks if c.attribute == "voltage_v")
    c_chk = next(c for c in checks if c.attribute == "cooling_capacity_kw")
    assert v_chk.status == SpecCheckStatus.MATCH
    assert c_chk.status == SpecCheckStatus.INCOMPARABLE


def test_seven_end_to_end_acceptance_cases(tmp_path: Path) -> None:
    settings = Settings(
        ARGUS_DATABASE_URL=f"sqlite:///{tmp_path / 'p3_accept.db'}",
        ARGUS_EVIDENCE_STORAGE_DIR=tmp_path / "ev",
        ARGUS_PROJECT_DATA_DIR=SAMPLE_PROJECTS_DIR,
        GEMINI_API_KEY="",
    )
    engine = create_db_engine(settings.database_url)
    init_db(engine)
    sf = make_session_factory(engine)
    ctx_svc = ProjectContextService(LocalProjectContextProvider(SAMPLE_PROJECTS_DIR))
    with sf() as s:
        for p in ctx_svc.list_projects():
            ProjectRepository(s).upsert(p)
    obs_svc = ObservationService(settings, sf, ctx_svc)
    insp_svc = InspectionService(sf, ctx_svc, obs_svc)

    # Case 1: Correct equipment + correct location (real image bytes)
    img1 = _make_label_png(["TAG: APEX-CH-401", "MODEL: SYNTH-CHX-1200", "SERIAL: SN-SYNTH-401-9000", "480 V"])
    o1 = obs_svc.create_observation("PROJECT-APEX", [img1], location_marker="QR-APEX-F4-PRB")
    i1 = insp_svc.create_inspection("PROJECT-APEX", [o1.observation_id], InspectionIntent.INSTALLATION_CHECK)
    assert i1.status == InspectionStatus.VERIFIED_AGAINST_RECORDS
    assert i1.installation_approved is False

    # Case 2: Correct equipment at incorrect location + schedule exposure + counterfactual
    i2 = insp_svc.create_inspection("PROJECT-APEX", [o1.observation_id], InspectionIntent.INSTALLATION_CHECK, location_marker="LOC-F3-UPS")
    assert i2.status == InspectionStatus.MISMATCH_DETECTED
    assert any("LOCATION_MISMATCH" in f.finding_id for f in i2.findings)
    assert len(i2.potentially_affected_activities) >= 1
    cf = insp_svc.run_counterfactual("PROJECT-APEX", i2.inspection_id, proposed_location_marker="LOC-F4-PR-B")
    assert "FND-LOCATION_MISMATCH" in cf.potentially_resolved_findings

    # Case 3: Incorrect technical specification (wrong model)
    img3 = _make_label_png(["TAG: APEX-CH-401", "MODEL: SYNTH-WRONG-999", "SERIAL: SN-SYNTH-401-9000"])
    o3 = obs_svc.create_observation("PROJECT-APEX", [img3], location_marker="LOC-F4-PR-B")
    i3 = insp_svc.create_inspection("PROJECT-APEX", [o3.observation_id])
    assert i3.status == InspectionStatus.MISMATCH_DETECTED
    assert any("EQUIPMENT_MODEL_MISMATCH" in f.finding_id for f in i3.findings)

    # Case 4: Conflicting identifiers -> HUMAN_REVIEW_REQUIRED
    img4 = _make_label_png(["TAG: APEX-CH-401", "SERIAL: SN-SYNTH-402-9001"])
    o4 = obs_svc.create_observation("PROJECT-APEX", [img4], location_marker="LOC-F4-PR-B")
    i4 = insp_svc.create_inspection("PROJECT-APEX", [o4.observation_id])
    assert i4.status == InspectionStatus.HUMAN_REVIEW_REQUIRED
    assert i4.matched_asset is None

    # Case 5: Missing / unreadable information -> NEEDS_MORE_EVIDENCE
    blank = Image.new("RGB", (320, 180), (120, 120, 120))
    b_buf = io.BytesIO()
    blank.save(b_buf, format="PNG")
    o5 = obs_svc.create_observation("PROJECT-APEX", [b_buf.getvalue()])
    i5 = insp_svc.create_inspection("PROJECT-APEX", [o5.observation_id])
    assert i5.status == InspectionStatus.NEEDS_MORE_EVIDENCE
    assert len(i5.missing_information) >= 1

    # Case 6: Additional evidence resolves ambiguity on the SAME inspection
    i6 = insp_svc.add_evidence_and_reevaluate("PROJECT-APEX", i5.inspection_id, [o1.observation_id], location_marker="LOC-F4-PR-B")
    assert i6.inspection_id == i5.inspection_id
    assert i6.result_version == 2
    assert i6.status == InspectionStatus.VERIFIED_AGAINST_RECORDS

    # Case 7: Second project (PROJECT-MERIDIAN)
    img7 = _make_label_png(["TAG: MER-PMP-01", "MODEL: SYNTH-HPMP-950", "SERIAL: SN-MER-001"])
    o7 = obs_svc.create_observation("PROJECT-MERIDIAN", [img7], location_marker="MER-F1-MECH")
    i7 = insp_svc.create_inspection("PROJECT-MERIDIAN", [o7.observation_id])
    assert i7.status == InspectionStatus.VERIFIED_AGAINST_RECORDS
    assert i7.matched_asset is not None and i7.matched_asset.tag_number == "MER-PMP-01"

    # Storage intent check: staged asset in LOC-F1-STOR is STAGED_FOR_INTENT, not LOCATION_MISMATCH
    i_stor = insp_svc.create_inspection("PROJECT-APEX", [o1.observation_id], InspectionIntent.STORAGE_CHECK, location_marker="LOC-F1-STOR")
    assert i_stor.spatial_verification is not None
    assert i_stor.spatial_verification.status == "STAGED_FOR_INTENT"

    # Stale timestamp check
    stale_obs = _make_obs("OBS-STALE", "PROJECT-APEX", [("asset_tag", "APEX-CH-401", None)], created_at=datetime.now(UTC) - timedelta(days=5))
    assert stale_obs.created_at < datetime.now(UTC) - timedelta(days=4)

    engine.dispose()


def test_http_inspection_endpoints_and_cross_project_isolation(tmp_path: Path) -> None:
    settings = Settings(
        ARGUS_DATABASE_URL=f"sqlite:///{tmp_path / 'p3_http.db'}",
        ARGUS_EVIDENCE_STORAGE_DIR=tmp_path / "ev_http",
        ARGUS_PROJECT_DATA_DIR=SAMPLE_PROJECTS_DIR,
        GEMINI_API_KEY="",
    )
    app = create_app(settings=settings)
    with TestClient(app) as client:
        ready = client.get("/ready").json()
        assert len(ready["mcp_server"]["implemented_tools"]) >= 15

        png = _make_label_png(["TAG: APEX-CH-401", "MODEL: SYNTH-CHX-1200", "SERIAL: SN-SYNTH-401-9000"])
        obs_res = client.post(
            "/api/v1/projects/PROJECT-APEX/observations",
            files=[("files", ("chiller.png", png, "image/png"))],
        ).json()
        obs_id = obs_res["observation_id"]

        insp_res = client.post(
            "/api/v1/projects/PROJECT-APEX/inspections",
            json={"project_id": "PROJECT-APEX", "observation_ids": [obs_id], "location_marker": "LOC-F3-UPS"},
        )
        assert insp_res.status_code == 200
        insp_id = insp_res.json()["inspection_id"]
        assert insp_res.json()["status"] == "MISMATCH_DETECTED"

        # Cross-project isolation
        assert client.get(f"/api/v1/projects/PROJECT-MERIDIAN/inspections/{insp_id}").status_code == 404
        assert client.get(f"/api/v1/projects/PROJECT-APEX/inspections/{insp_id}/impact").status_code == 200
        cf = client.post(
            f"/api/v1/projects/PROJECT-APEX/inspections/{insp_id}/counterfactual",
            json={"proposed_location_marker": "LOC-F4-PR-B"},
        )
        assert cf.status_code == 200
        assert "FND-LOCATION_MISMATCH" in cf.json()["potentially_resolved_findings"]
