"""End-to-end Phase 4 adaptive agent smoke test (pause -> resume -> completed)."""

import io
import json
import sys
from pathlib import Path

from PIL import Image

from argus.core.config import Settings
from argus.core.database import create_db_engine, init_db, make_session_factory
from argus.providers.local_provider import LocalProjectContextProvider
from argus.repositories.persistence import ProjectRepository
from argus.services.context_service import ProjectContextService
from argus.services.inspection_service import InspectionService
from argus.services.investigation_service import InvestigationService
from argus.services.observation_service import ObservationService
from argus.services.review_service import ReviewService


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    sample_dir = repo_root / "data" / "sample_projects"
    obs_img = sample_dir / "project_apex" / "observations" / "obs_01_nameplate.png"

    settings = Settings(
        ARGUS_DATABASE_URL="sqlite:////tmp/argus_p4_smoke.db",
        ARGUS_EVIDENCE_STORAGE_DIR="/tmp/argus_p4_smoke_ev",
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

    blank = Image.new("RGB", (320, 180), (120, 120, 120))
    buf = io.BytesIO()
    blank.save(buf, format="PNG")

    paused = inv_svc.start_investigation("PROJECT-APEX", image_payloads=[buf.getvalue()])
    resumed = inv_svc.resume_investigation(
        "PROJECT-APEX",
        paused.run_id,
        image_payloads=[obs_img.read_bytes()],
        location_marker="LOC-F4-PR-B",
    )

    print(
        json.dumps(
            {
                "run_id": resumed.run_id,
                "initial_state": paused.state.value,
                "initial_evidence_requests": [r.missing_field for r in paused.pending_evidence_requests],
                "resumed_state": resumed.state.value,
                "final_verdict": resumed.inspection_result.status.value if resumed.inspection_result else None,
                "tool_steps": len(resumed.tool_history),
                "result_versions": resumed.result_versions,
            },
            indent=2,
        )
    )
    engine.dispose()
    return 0


if __name__ == "__main__":
    sys.exit(main())
