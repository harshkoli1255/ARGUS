"""End-to-end Phase 3 image-to-decision inspection smoke test."""

import json
import sys
from pathlib import Path

from argus.core.config import Settings
from argus.core.database import create_db_engine, init_db, make_session_factory
from argus.providers.local_provider import LocalProjectContextProvider
from argus.repositories.persistence import ProjectRepository
from argus.schemas.inspection import InspectionIntent
from argus.services.context_service import ProjectContextService
from argus.services.inspection_service import InspectionService
from argus.services.observation_service import ObservationService


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    sample_dir = repo_root / "data" / "sample_projects"
    obs_img = sample_dir / "project_apex" / "observations" / "obs_01_nameplate.png"

    settings = Settings(
        ARGUS_DATABASE_URL="sqlite:////tmp/argus_p3_smoke.db",
        ARGUS_EVIDENCE_STORAGE_DIR="/tmp/argus_p3_smoke_ev",
        ARGUS_PROJECT_DATA_DIR=sample_dir,
        GEMINI_API_KEY="",  # Exercise local OCR + deterministic neuro-symbolic reasoning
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

    obs = obs_svc.create_observation("PROJECT-APEX", [obs_img.read_bytes()], location_marker="LOC-F3-UPS")
    insp = insp_svc.create_inspection("PROJECT-APEX", [obs.observation_id], InspectionIntent.INSTALLATION_CHECK)
    cf = insp_svc.run_counterfactual("PROJECT-APEX", insp.inspection_id, proposed_location_marker="LOC-F4-PR-B")

    print(
        json.dumps(
            {
                "observation_id": obs.observation_id,
                "inspection_id": insp.inspection_id,
                "status": insp.status.value,
                "installation_approved": insp.installation_approved,
                "matched_asset": insp.matched_asset.model_dump(mode="json") if insp.matched_asset else None,
                "findings": [f.finding_id for f in insp.findings],
                "potentially_affected_activities": insp.potentially_affected_activities,
                "counterfactual_resolved": cf.potentially_resolved_findings,
            },
            indent=2,
        )
    )
    engine.dispose()
    return 0


if __name__ == "__main__":
    sys.exit(main())
