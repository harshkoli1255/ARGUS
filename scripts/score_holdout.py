"""Independent holdout prediction and scoring harness.

Step 1 (`predict`): Reads an input-only manifest (no expected labels), executes ARGUS
end-to-end (perception + contextual reasoning), and writes raw immutable predictions.
Step 2 (`score`): Compares saved predictions against a separate ground-truth JSON file.
"""

import argparse
import json
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from argus.core.config import Settings
from argus.core.database import create_db_engine, init_db, make_session_factory
from argus.providers.local_provider import LocalProjectContextProvider
from argus.repositories.persistence import ProjectRepository
from argus.schemas.inspection import InspectionIntent, InspectionStatus
from argus.services.context_service import ProjectContextService
from argus.services.inspection_service import InspectionService
from argus.services.observation_service import ObservationService

FORBIDDEN_INPUT_KEYS = {
    "expected_inspection_status",
    "expected_status",
    "expected_outcome",
    "expected_finding_types",
    "expected_findings",
    "correct_asset_id",
}


def cmd_predict(manifest_path: Path, project_dir: Path, out_path: Path) -> None:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    cases = manifest.get("cases", [])
    for c in cases:
        leaked = FORBIDDEN_INPUT_KEYS.intersection(c.keys())
        if leaked:
            raise ValueError(f"Input-only manifest case '{c.get('case_id')}' contains forbidden ground-truth keys: {leaked}")

    repo_root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        settings = Settings(
            ARGUS_DATABASE_URL=f"sqlite:///{tmp_path / 'holdout.db'}",
            ARGUS_EVIDENCE_STORAGE_DIR=tmp_path / "evidence",
            ARGUS_PROJECT_DATA_DIR=project_dir,
        )
        engine = create_db_engine(settings.database_url)
        init_db(engine)
        sf = make_session_factory(engine)
        ctx_svc = ProjectContextService(LocalProjectContextProvider(project_dir))
        with sf() as s:
            for p in ctx_svc.list_projects():
                ProjectRepository(s).upsert(p)
        obs_svc = ObservationService(settings, sf, ctx_svc)
        insp_svc = InspectionService(sf, ctx_svc, obs_svc)

        predictions = []
        for c in cases:
            t0 = time.perf_counter()
            files: list[bytes] = []
            for rel in c.get("image_paths", []):
                img_p = Path(rel) if Path(rel).is_absolute() else repo_root / rel
                files.append(img_p.read_bytes())
            obs = obs_svc.create_observation(
                c["project_id"],
                files,
                location_marker=c.get("location_marker"),
                asset_tag_hint=c.get("asset_tag_hint"),
                notes=c.get("text_note"),
            )
            res = insp_svc.create_inspection(
                project_id=c["project_id"],
                observation_ids=[obs.observation_id],
                intent=InspectionIntent(c.get("intent", "INSTALLATION_CHECK")),
                asset_tag_hint=c.get("asset_tag_hint"),
                location_marker=c.get("location_marker"),
            )
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            predictions.append({
                "case_id": c["case_id"],
                "project_id": c["project_id"],
                "predicted_status": res.status.value,
                "installation_approved": res.installation_approved,
                "matched_asset_id": res.entity_resolution.matched_asset_id if res.entity_resolution else None,
                "finding_ids": [f.finding_id for f in res.findings],
                "evidence_ref_count": sum(len(f.evidence_refs) for f in res.findings),
                "latency_ms": elapsed_ms,
            })
        engine.dispose()

    payload = {
        "generated_at": datetime.now(UTC).isoformat(),
        "manifest": str(manifest_path),
        "total_cases": len(predictions),
        "predictions": predictions,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Saved {len(predictions)} blind predictions to {out_path}")


def cmd_score(predictions_path: Path, gt_path: Path, out_path: Path) -> None:
    preds = {p["case_id"]: p for p in json.loads(predictions_path.read_text(encoding="utf-8"))["predictions"]}
    gt_items = json.loads(gt_path.read_text(encoding="utf-8"))
    if isinstance(gt_items, dict):
        gt_items = gt_items.get("cases", [])

    total = len(gt_items)
    exact = 0
    false_verif = 0
    non_verif_total = 0
    for g in gt_items:
        cid = g["case_id"]
        exp = g["expected_inspection_status"]
        pred = preds.get(cid, {}).get("predicted_status")
        if pred == exp:
            exact += 1
        if exp != InspectionStatus.VERIFIED_AGAINST_RECORDS.value:
            non_verif_total += 1
            if pred == InspectionStatus.VERIFIED_AGAINST_RECORDS.value:
                false_verif += 1

    summary = {
        "scored_at": datetime.now(UTC).isoformat(),
        "total_cases": total,
        "exact_status_match": f"{exact}/{total}",
        "false_verifications": f"{false_verif}/{total}",
        "false_verification_rate_among_non_verified": round(false_verif / max(1, non_verif_total), 4),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="ARGUS Independent Holdout Prediction & Scoring")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_pred = sub.add_parser("predict")
    p_pred.add_argument("--manifest", type=Path, required=True)
    p_pred.add_argument("--project-dir", type=Path, required=True)
    p_pred.add_argument("--out", type=Path, required=True)

    p_score = sub.add_parser("score")
    p_score.add_argument("--predictions", type=Path, required=True)
    p_score.add_argument("--ground-truth", type=Path, required=True)
    p_score.add_argument("--out", type=Path, required=True)

    args = parser.parse_args()
    if args.cmd == "predict":
        cmd_predict(args.manifest, args.project_dir, args.out)
    else:
        cmd_score(args.predictions, args.ground_truth, args.out)
