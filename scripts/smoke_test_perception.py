"""End-to-end perception-to-project-context vertical slice smoke test."""

import json
import sys
from pathlib import Path

from argus.core.config import Settings
from argus.core.database import create_db_engine, init_db, make_session_factory
from argus.providers.local_provider import LocalProjectContextProvider
from argus.repositories.persistence import ProjectRepository
from argus.services.context_service import ProjectContextService
from argus.services.observation_service import ObservationService


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    sample_dir = repo_root / "data" / "sample_projects"
    obs_img = sample_dir / "project_apex" / "observations" / "obs_01_nameplate.png"

    if not obs_img.is_file():
        print(f"ERROR: Missing sample observation image {obs_img}")
        return 1

    settings = Settings(
        ARGUS_DATABASE_URL="sqlite:////tmp/argus_p2_smoke.db",
        ARGUS_EVIDENCE_STORAGE_DIR="/tmp/argus_p2_smoke_evidence",
        ARGUS_PROJECT_DATA_DIR=sample_dir,
    )
    engine = create_db_engine(settings.database_url)
    init_db(engine)
    session_factory = make_session_factory(engine)
    provider = LocalProjectContextProvider(sample_dir)
    ctx_service = ProjectContextService(provider)
    with session_factory() as session:
        repo = ProjectRepository(session)
        for proj in ctx_service.list_projects():
            repo.upsert(proj)

    obs_service = ObservationService(
        settings=settings,
        session_factory=session_factory,
        context_service=ctx_service,
    )
    res = obs_service.create_observation(
        project_id="PROJECT-APEX",
        image_payloads=[obs_img.read_bytes()],
        location_marker="QR-APEX-F4-PRB",
    )
    print(
        json.dumps(
            {
                "observation_id": res.observation_id,
                "perception_status": res.perception_status.value,
                "degraded_mode": res.degraded_mode,
                "model_availability": res.model_availability,
                "fused_attributes": [a.name for a in res.fused_attributes],
                "vertical_slice_match": res.vertical_slice_match.model_dump(mode="json")
                if res.vertical_slice_match
                else None,
                "latency_ms": res.processing_duration_ms,
                "runtime_metadata": res.runtime_metadata.model_dump(mode="json"),
            },
            indent=2,
        )
    )
    engine.dispose()
    return 0


if __name__ == "__main__":
    sys.exit(main())
