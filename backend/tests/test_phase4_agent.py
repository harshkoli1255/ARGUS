"""Phase 4 tests for adaptive agent state machine, budgets, memory, review queue, and Demos A-J."""

import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from argus.api.main import create_app
from argus.core.config import Settings
from argus.core.database import create_db_engine, init_db, make_session_factory
from argus.providers.local_provider import LocalProjectContextProvider
from argus.repositories.persistence import ProjectRepository
from argus.schemas.inspection import InspectionIntent, InspectionStatus
from argus.services.context_service import ProjectContextService
from argus.services.contextual_memory_service import ContextualMemoryService
from argus.services.inspection_service import InspectionService
from argus.services.investigation_service import InvestigationService
from argus.services.observation_service import ObservationService
from argus.services.review_service import ReviewService, ReviewStatus
from argus.workflows.agent_state import (
    AgentRunState,
    ExecutionBudget,
    InvalidStateTransitionError,
    assert_valid_transition,
)
from argus.workflows.tool_planner import validate_model_proposed_tool
from argus.workflows.tool_registry import AgentToolRegistry, build_default_tool_specs

REPO_ROOT = Path(__file__).resolve().parents[2]
SAMPLE_PROJECTS_DIR = REPO_ROOT / "data" / "sample_projects"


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


def test_agent_state_transitions_and_tool_allowlist() -> None:
    assert_valid_transition(AgentRunState.CREATED, AgentRunState.VALIDATING_INPUT)
    with pytest.raises(InvalidStateTransitionError):
        assert_valid_transition(AgentRunState.CREATED, AgentRunState.COMPLETED)

    reg = AgentToolRegistry()
    for spec in build_default_tool_specs():
        reg.register(spec, lambda **kw: kw)

    ok, _ = validate_model_proposed_tool("resolve_equipment_identity", reg, remaining_budget=5)
    assert ok is True
    bad, msg = validate_model_proposed_tool("rm_rf_everything", reg, remaining_budget=5)
    assert bad is False
    assert "not in allowlisted" in msg
    zero_b, _ = validate_model_proposed_tool("resolve_equipment_identity", reg, remaining_budget=0)
    assert zero_b is False


def test_phase4_ten_demos_and_restart_recovery(tmp_path: Path) -> None:
    db_url = f"sqlite:///{tmp_path / 'p4_demos.db'}"
    ev_dir = tmp_path / "p4_ev"
    settings = Settings(
        ARGUS_DATABASE_URL=db_url,
        ARGUS_EVIDENCE_STORAGE_DIR=ev_dir,
        ARGUS_PROJECT_DATA_DIR=SAMPLE_PROJECTS_DIR,
        GEMINI_API_KEY="",
    )
    engine = create_db_engine(db_url)
    init_db(engine)
    sf = make_session_factory(engine)
    ctx_svc = ProjectContextService(LocalProjectContextProvider(SAMPLE_PROJECTS_DIR))
    with sf() as s:
        for p in ctx_svc.list_projects():
            ProjectRepository(s).upsert(p)
    obs_svc = ObservationService(settings, sf, ctx_svc)
    insp_svc = InspectionService(sf, ctx_svc, obs_svc)
    rev_svc = ReviewService(sf)
    mem_svc = ContextualMemoryService(sf, ctx_svc)
    inv_svc = InvestigationService(sf, ctx_svc, obs_svc, insp_svc, rev_svc)

    # Demo A: Complete observation -> COMPLETED + VERIFIED_AGAINST_RECORDS
    img_ok = _make_label_png(["TAG: APEX-CH-401", "MODEL: SYNTH-CHX-1200", "SERIAL: SN-SYNTH-401-9000", "480 V"])
    run_a = inv_svc.start_investigation(
        "PROJECT-APEX",
        image_payloads=[img_ok],
        location_marker="QR-APEX-F4-PRB",
    )
    assert run_a.state == AgentRunState.COMPLETED
    assert run_a.inspection_result is not None
    assert run_a.inspection_result.status == InspectionStatus.VERIFIED_AGAINST_RECORDS
    assert len(run_a.tool_history) >= 5

    # Demo B: Incorrect installation location -> MISMATCH_DETECTED + schedule exposure + review queue
    run_b = inv_svc.start_investigation(
        "PROJECT-APEX",
        image_payloads=[img_ok],
        location_marker="LOC-F3-UPS",
    )
    assert run_b.inspection_result is not None
    assert run_b.inspection_result.status == InspectionStatus.MISMATCH_DETECTED
    assert "ACT-ELEC-CH401" in run_b.inspection_result.potentially_affected_activities

    # Demo C & D & J: Ambiguous/blank -> AWAITING_EVIDENCE -> Restart -> Resume same run_id -> COMPLETED
    blank = Image.new("RGB", (320, 180), (120, 120, 120))
    b_buf = io.BytesIO()
    blank.save(b_buf, format="PNG")
    run_c = inv_svc.start_investigation("PROJECT-APEX", image_payloads=[b_buf.getvalue()])
    assert run_c.state == AgentRunState.AWAITING_EVIDENCE
    assert len(run_c.pending_evidence_requests) >= 1

    # Simulate backend restart with fresh InvestigationService reading same SQLite DB
    inv_restarted = InvestigationService(sf, ctx_svc, obs_svc, insp_svc, rev_svc)
    resumed = inv_restarted.resume_investigation(
        "PROJECT-APEX",
        run_c.run_id,
        image_payloads=[img_ok],
        location_marker="LOC-F4-PR-B",
    )
    assert resumed.run_id == run_c.run_id
    assert resumed.inspection_id == run_c.inspection_id
    assert resumed.state == AgentRunState.COMPLETED
    assert resumed.result_versions == [1, 2]

    # Demo E: Multiple simultaneous findings (wrong model + wrong location)
    img_bad = _make_label_png(["TAG: APEX-CH-401", "MODEL: SYNTH-WRONG-999", "SERIAL: SN-SYNTH-401-9000"])
    run_e = inv_svc.start_investigation("PROJECT-APEX", image_payloads=[img_bad], location_marker="LOC-F3-UPS")
    assert run_e.inspection_result is not None
    assert len(run_e.inspection_result.findings) >= 2

    # Demo F: Contextual memory history
    hist = mem_svc.get_asset_history("PROJECT-APEX", "APEX-CH-401")
    assert hist["movement_between_observations"] is True
    assert len(hist["observation_timeline"]) >= 3

    # Demo H: Degraded mode verified (GEMINI_API_KEY="")
    assert any(t.tool_name == "analyze_observation" and t.output_summary.get("degraded_mode") is True for t in run_a.tool_history)

    # Demo I: Second project (PROJECT-MERIDIAN)
    img_mer = _make_label_png(["TAG: MER-PMP-01", "MODEL: SYNTH-HPMP-950", "SERIAL: SN-MER-001"])
    run_i = inv_svc.start_investigation("PROJECT-MERIDIAN", image_payloads=[img_mer], location_marker="MER-F1-MECH")
    assert run_i.state == AgentRunState.COMPLETED
    assert run_i.inspection_result is not None
    assert run_i.inspection_result.status == InspectionStatus.VERIFIED_AGAINST_RECORDS

    # Budget exhaustion safeguard
    run_budget = inv_svc.start_investigation(
        "PROJECT-APEX",
        image_payloads=[img_ok],
        budget=ExecutionBudget(max_tool_calls=2),
    )
    assert run_budget.state == AgentRunState.AWAITING_HUMAN_REVIEW
    assert run_budget.failure_details is not None

    # Review queue requires documented reason
    queue = rev_svc.list_queue("PROJECT-APEX")
    assert len(queue) >= 1
    with pytest.raises(ValueError):
        rev_svc.update_status("PROJECT-APEX", queue[0].review_id, ReviewStatus.REVIEWED, "")
    updated_rev = rev_svc.update_status("PROJECT-APEX", queue[0].review_id, ReviewStatus.REVIEWED, "Verified by supervisor")
    assert updated_rev.engineering_clearance_granted is False

    engine.dispose()


def test_http_agent_runs_memory_and_review_queue(tmp_path: Path) -> None:
    settings = Settings(
        ARGUS_DATABASE_URL=f"sqlite:///{tmp_path / 'p4_http.db'}",
        ARGUS_EVIDENCE_STORAGE_DIR=tmp_path / "ev_p4",
        ARGUS_PROJECT_DATA_DIR=SAMPLE_PROJECTS_DIR,
        GEMINI_API_KEY="",
    )
    app = create_app(settings=settings)
    with TestClient(app) as client:
        ready = client.get("/ready").json()
        assert len(ready["mcp_server"]["implemented_tools"]) == 20

        png = _make_label_png(["TAG: APEX-CH-401", "MODEL: SYNTH-CHX-1200", "SERIAL: SN-SYNTH-401-9000"])
        obs = client.post(
            "/api/v1/projects/PROJECT-APEX/observations",
            files=[("files", ("ch.png", png, "image/png"))],
        ).json()

        run_res = client.post(
            "/api/v1/projects/PROJECT-APEX/agent-runs",
            json={"observation_ids": [obs["observation_id"]], "location_marker": "LOC-F3-UPS"},
        )
        assert run_res.status_code == 200
        run_id = run_res.json()["run_id"]

        assert client.get(f"/api/v1/projects/PROJECT-APEX/agent-runs/{run_id}/trace").status_code == 200
        assert client.get("/api/v1/projects/PROJECT-APEX/equipment/APEX-CH-401/history").status_code == 200
        assert client.get("/api/v1/projects/PROJECT-APEX/review-queue").status_code == 200
        # Cross-project isolation
        assert client.get(f"/api/v1/projects/PROJECT-MERIDIAN/agent-runs/{run_id}").status_code == 404


def test_delivery_receiving_without_quantity_or_model_abstains(tmp_path: Path) -> None:
    """Regression test: DELIVERY_RECEIVING with no observed quantity or model must not verify."""
    settings = Settings(
        ARGUS_DATABASE_URL=f"sqlite:///{tmp_path / 'p4_del_gate.db'}",
        ARGUS_EVIDENCE_STORAGE_DIR=tmp_path / "ev_del",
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

    # Tag-only label in PROJECT-MERIDIAN receiving dock (no model, no quantity)
    tag_only = _make_label_png(["TAG: MER-PMP-01"])
    obs = obs_svc.create_observation("PROJECT-MERIDIAN", [tag_only], location_marker="MER-F1-RECV")
    res = insp_svc.create_inspection("PROJECT-MERIDIAN", [obs.observation_id], InspectionIntent.DELIVERY_RECEIVING)
    assert res.status == InspectionStatus.NEEDS_MORE_EVIDENCE
    assert res.installation_approved is False
    engine.dispose()
