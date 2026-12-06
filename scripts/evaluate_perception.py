"""Perception benchmark script comparing Local OCR+QR vs. ARGUS Fusion on Phase 1 fixtures.

Never reads filenames or scenario labels as extraction inputs.
Reports exact sample counts, denominators, latency, and model cost.
"""

import argparse
import json
import sys
from pathlib import Path

from argus.core.config import Settings
from argus.core.database import create_db_engine, init_db, make_session_factory
from argus.providers.local_provider import LocalProjectContextProvider
from argus.repositories.persistence import ProjectRepository
from argus.services.context_service import ProjectContextService
from argus.services.observation_service import ObservationService


def run_benchmark(with_gemini: bool = False, limit: int = 32) -> dict:
    repo_root = Path(__file__).resolve().parent.parent
    sample_dir = repo_root / "data" / "sample_projects"
    obs_dir = sample_dir / "project_apex" / "observations"
    images = sorted(obs_dir.glob("obs_*.png"))[:limit]

    settings = Settings(
        ARGUS_DATABASE_URL="sqlite:////tmp/argus_eval_bench.db",
        ARGUS_EVIDENCE_STORAGE_DIR="/tmp/argus_eval_evidence",
        ARGUS_PROJECT_DATA_DIR=sample_dir,
        GEMINI_API_KEY="" if not with_gemini else None,
    )
    if with_gemini:
        # Load real .env key when explicitly requested
        settings = Settings(
            _env_file=str(repo_root / ".env"),
            ARGUS_DATABASE_URL="sqlite:////tmp/argus_eval_bench.db",
            ARGUS_EVIDENCE_STORAGE_DIR="/tmp/argus_eval_evidence",
            ARGUS_PROJECT_DATA_DIR=sample_dir,
        )

    engine = create_db_engine(settings.database_url)
    init_db(engine)
    session_factory = make_session_factory(engine)
    provider = LocalProjectContextProvider(sample_dir)
    ctx_service = ProjectContextService(provider)
    with session_factory() as session:
        repo = ProjectRepository(session)
        for p in ctx_service.list_projects():
            repo.upsert(p)

    obs_service = ObservationService(
        settings=settings,
        session_factory=session_factory,
        context_service=ctx_service,
    )

    n = len(images)
    tag_hits = 0
    serial_hits = 0
    qr_hits = 0
    conflict_count = 0
    latencies: list[float] = []
    total_cost = 0.0

    for img_path in images:
        res = obs_service.create_observation(
            project_id="PROJECT-APEX",
            image_payloads=[img_path.read_bytes()],
        )
        names = {a.name for a in res.fused_attributes}
        if "asset_tag" in names:
            tag_hits += 1
        if "serial_number" in names:
            serial_hits += 1
        if res.decoded_markers:
            qr_hits += 1
        if res.conflicts:
            conflict_count += 1
        latencies.append(res.processing_duration_ms)
        total_cost += res.runtime_metadata.estimated_cost_usd

    engine.dispose()
    avg_lat = round(sum(latencies) / n, 2) if n else 0.0
    return {
        "mode": "ARGUS_FUSION_WITH_GEMINI" if with_gemini else "LOCAL_OCR_AND_QR_ONLY",
        "sample_count": n,
        "asset_tag_extracted": f"{tag_hits}/{n}",
        "serial_number_extracted": f"{serial_hits}/{n}",
        "qr_decoded_images": f"{qr_hits}/{n}",
        "conflicts_detected": conflict_count,
        "avg_latency_ms": avg_lat,
        "total_estimated_cost_usd": round(total_cost, 6),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark ARGUS Phase 2 perception.")
    parser.add_argument("--with-gemini", action="store_true", help="Include live Gemini calls.")
    parser.add_argument("--limit", type=int, default=32, help="Number of fixture images.")
    args = parser.parse_args()

    local_report = run_benchmark(with_gemini=False, limit=args.limit)
    results = {"local_ocr_qr": local_report}
    if args.with_gemini:
        results["argus_fusion_gemini"] = run_benchmark(with_gemini=True, limit=min(args.limit, 6))
    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
