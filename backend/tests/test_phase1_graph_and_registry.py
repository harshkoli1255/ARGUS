"""Phase 1 tests for multi-project loading, evidence registry, graph integrity, and HTTP APIs."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from argus.api.main import create_app
from argus.core.config import Settings
from argus.evidence.graph import ConstructionEvidenceGraph
from argus.evidence.registry import EvidenceRegistry, UnsafePathError
from argus.providers.local_provider import LocalProjectContextProvider
from argus.schemas.domain import ProjectContextBundle
from argus.services.ingestion_validator import validate_project_bundle

REPO_ROOT = Path(__file__).resolve().parents[2]
SAMPLE_PROJECTS_DIR = REPO_ROOT / "data" / "sample_projects"
EVAL_DIR = REPO_ROOT / "data" / "evaluation"


def test_multi_project_loading_and_validation() -> None:
    provider = LocalProjectContextProvider(SAMPLE_PROJECTS_DIR)
    projects = provider.list_projects()
    ids = {p.project_id for p in projects}
    assert {"PROJECT-APEX", "PROJECT-MERIDIAN"}.issubset(ids)

    apex_bundle = provider.get_project_context("PROJECT-APEX")
    meridian_bundle = provider.get_project_context("PROJECT-MERIDIAN")

    assert len(apex_bundle.assets) == 30
    assert len(apex_bundle.locations) == 12
    assert len(apex_bundle.schedule_activities) == 40

    apex_val = validate_project_bundle(apex_bundle, SAMPLE_PROJECTS_DIR / "project_apex")
    mer_val = validate_project_bundle(meridian_bundle, SAMPLE_PROJECTS_DIR / "project_meridian")
    assert apex_val["valid"] is True, apex_val["errors"]
    assert mer_val["valid"] is True, mer_val["errors"]


def test_graph_detects_schedule_cycle_and_invalid_reference() -> None:
    provider = LocalProjectContextProvider(SAMPLE_PROJECTS_DIR)
    raw = provider.get_project_context("PROJECT-MERIDIAN").model_dump()
    # Inject cycle: ACT-MER-001 depends on ACT-MER-002 while ACT-MER-002 depends on ACT-MER-001
    raw["schedule_activities"][0]["predecessor_ids"] = ["ACT-MER-002"]
    # Inject invalid location reference
    raw["assets"][0]["planned_location_id"] = "NON-EXISTENT-LOC"
    broken = ProjectContextBundle.model_validate(raw)

    report = validate_project_bundle(broken)
    assert report["valid"] is False
    assert any("missing planned_location_id" in e for e in report["errors"])
    assert any("Graph integrity failed" in e for e in report["errors"])


def test_evidence_registry_prevents_path_traversal_and_verifies_pdf() -> None:
    provider = LocalProjectContextProvider(SAMPLE_PROJECTS_DIR)
    apex_dir = SAMPLE_PROJECTS_DIR / "project_apex"
    bundle = provider.get_project_context("PROJECT-APEX")
    registry = EvidenceRegistry(apex_dir, bundle.evidence_registry)

    with pytest.raises(UnsafePathError):
        registry.resolve_safe_path("../../.env")

    resolved = registry.resolve_evidence("EV-ASSET-APEX-CH-401")
    assert resolved["hash_verified"] is True
    assert resolved["excerpt_verified_in_file"] is True
    assert resolved["provenance_mode"] == "extracted_from_source_file"


def test_graph_queries_asset_location_and_schedule() -> None:
    provider = LocalProjectContextProvider(SAMPLE_PROJECTS_DIR)
    bundle = provider.get_project_context("PROJECT-APEX")
    graph = ConstructionEvidenceGraph.from_bundle(bundle)

    asset_ctx = graph.get_asset_context("APEX-CH-401")
    assert asset_ctx["node_data"]["tag_number"] == "APEX-CH-401"
    assert len(asset_ctx["outgoing_relationships"]) >= 4

    loc_ctx = graph.get_location_equipment("LOC-F4-PR-B")
    assert any(a["tag_number"] == "APEX-CH-401" for a in loc_ctx["planned_equipment"])

    sched = graph.get_schedule_dependencies("ACT-RIG-CH401")
    assert "ACT-ELEC-CH401" in sched["downstream_affected_activities"]


def test_phase1_http_endpoints_and_path_safety(tmp_path: Path) -> None:
    settings = Settings(
        ARGUS_DATABASE_URL=f"sqlite:///{tmp_path / 'p1_api.db'}",
        ARGUS_PROJECT_DATA_DIR=SAMPLE_PROJECTS_DIR,
    )
    app = create_app(settings=settings)
    with TestClient(app) as client:
        assert client.get("/api/v1/manifest").status_code == 200
        assert client.get("/api/v1/projects/PROJECT-APEX/equipment").json()["count"] == 30
        assert client.get("/api/v1/projects/PROJECT-MERIDIAN/equipment").json()["count"] == 2
        assert client.get("/api/v1/projects/PROJECT-APEX/equipment/APEX-CH-401/graph").status_code == 200
        assert client.get("/api/v1/projects/PROJECT-APEX/locations").json()["count"] == 12
        assert client.get("/api/v1/projects/PROJECT-APEX/documents/DOC-MECH-004/revisions").status_code == 200
        assert client.get("/api/v1/projects/PROJECT-APEX/schedule/ACT-RIG-CH401/dependencies").status_code == 200
        assert client.get("/api/v1/projects/PROJECT-APEX/evidence/EV-ASSET-APEX-CH-401").status_code == 200
        fps = client.get("/api/v1/projects/PROJECT-APEX/floorplans").json()["floorplans"]
        assert len(fps) == 4
        svg_res = client.get(f"/api/v1/projects/PROJECT-APEX/floorplans/{fps[0]}")
        assert svg_res.status_code == 200
        assert "<svg" in svg_res.text
        # Path traversal attempt must fail cleanly
        bad_fp = client.get("/api/v1/projects/PROJECT-APEX/floorplans/..%2F..%2F.env")
        assert bad_fp.status_code in (400, 404)


def test_evaluation_dataset_separation_and_coverage() -> None:
    dev = json.loads((EVAL_DIR / "dev_scenarios.json").read_text(encoding="utf-8"))
    ev = json.loads((EVAL_DIR / "eval_scenarios.json").read_text(encoding="utf-8"))
    assert len(dev) >= 25
    assert len(ev) >= 20
    assert len(dev) + len(ev) >= 50
    dev_ids = {s["scenario_id"] for s in dev}
    ev_ids = {s["scenario_id"] for s in ev}
    assert dev_ids.isdisjoint(ev_ids)
