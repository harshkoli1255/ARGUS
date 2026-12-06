"""Evaluate adaptive ARGUS agent vs. fixed single-pass verification on equivalent inputs."""

import io
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from argus.core.config import Settings
from argus.core.database import create_db_engine, init_db, make_session_factory
from argus.providers.local_provider import LocalProjectContextProvider
from argus.repositories.persistence import ProjectRepository
from argus.services.context_service import ProjectContextService
from argus.services.inspection_service import InspectionService
from argus.services.investigation_service import InvestigationService
from argus.services.observation_service import ObservationService
from argus.services.review_service import ReviewService
from argus.workflows.agent_state import AgentRunState


def _png(lines: list[str]) -> bytes:
    img = Image.new("RGB", (560, 240), (240, 242, 245))
    draw = ImageDraw.Draw(img)
    y = 28
    for ln in lines:
        draw.text((24, y), ln, fill=(10, 15, 25))
        y += 30
    b = io.BytesIO()
    img.save(b, format="PNG")
    return b.getvalue()


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    sample_dir = repo_root / "data" / "sample_projects"
    settings = Settings(
        ARGUS_DATABASE_URL="sqlite:////tmp/argus_p4_eval.db",
        ARGUS_EVIDENCE_STORAGE_DIR="/tmp/argus_p4_eval_ev",
        ARGUS_PROJECT_DATA_DIR=sample_dir,
        GEMINI_API_KEY="",
    )
    engine = create_db_engine(settings.database_url)
    init_db(engine)
    sf = make_session_factory(engine)
    ctx_svc = ProjectContextService(LocalProjectContextProvider(sample_dir))
    with sf() as s:
        for p in ctx_svc.list_projects():
            ProjectRepository(s).upsert(p)
    obs_svc = ObservationService(settings, sf, ctx_svc)
    insp_svc = InspectionService(sf, ctx_svc, obs_svc)
    rev_svc = ReviewService(sf)
    inv_svc = InvestigationService(sf, ctx_svc, obs_svc, insp_svc, rev_svc)

    ok_img = _png(["TAG: APEX-CH-401", "MODEL: SYNTH-CHX-1200", "SERIAL: SN-SYNTH-401-9000", "480 V"])
    bad_img = _png(["TAG: APEX-CH-401", "MODEL: SYNTH-BAD-999", "SERIAL: SN-SYNTH-401-9000"])
    blank_img = _png([])

    cases = [
        ("complete_ok", ok_img, "LOC-F4-PR-B", None),
        ("wrong_loc", ok_img, "LOC-F3-UPS", None),
        ("wrong_model", bad_img, "LOC-F4-PR-B", None),
        ("blank_then_resume", blank_img, None, ok_img),
        ("second_project", _png(["TAG: MER-PMP-01", "MODEL: SYNTH-HPMP-950", "SERIAL: SN-MER-001"]), "MER-F1-MECH", None),
    ]

    completed = 0
    paused_then_resolved = 0
    total_tools = 0
    total_elapsed = 0.0
    valid_citations = 0

    for name, img, loc, follow_up in cases:
        pid = "PROJECT-MERIDIAN" if name == "second_project" else "PROJECT-APEX"
        run = inv_svc.start_investigation(pid, image_payloads=[img], location_marker=loc)
        if follow_up is not None and run.state == AgentRunState.AWAITING_EVIDENCE:
            run = inv_svc.resume_investigation(pid, run.run_id, image_payloads=[follow_up], location_marker="LOC-F4-PR-B")
            if run.state == AgentRunState.COMPLETED:
                paused_then_resolved += 1
        if run.state in (AgentRunState.COMPLETED, AgentRunState.AWAITING_HUMAN_REVIEW):
            completed += 1
        total_tools += run.budget_used.tool_calls
        total_elapsed += run.budget_used.elapsed_ms
        if run.inspection_result and all(len(f.evidence_refs) >= 1 for f in run.inspection_result.findings):
            valid_citations += 1

    report = {
        "sample_count": len(cases),
        "completed_or_escalated": f"{completed}/{len(cases)}",
        "paused_and_resumed_resolution": f"{paused_then_resolved}/1",
        "valid_citations": f"{valid_citations}/{len(cases)}",
        "avg_tool_calls": round(total_tools / len(cases), 2),
        "avg_orchestration_ms": round(total_elapsed / len(cases), 2),
    }
    print(json.dumps(report, indent=2))
    engine.dispose()
    return 0


if __name__ == "__main__":
    sys.exit(main())
