"""Contextual reasoning & fair perception evaluation script for Phase 3.

Evaluates:
A. Deterministic reasoning across dev_scenarios.json (never passing expected answers to engine).
B. End-to-end image-to-decision on eligible fixture images (nameplates vs. QR markers separated).
"""

import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from argus.core.config import Settings
from argus.core.database import create_db_engine, init_db, make_session_factory
from argus.evidence.graph import ConstructionEvidenceGraph
from argus.providers.local_provider import LocalProjectContextProvider
from argus.reasoning.decision_engine import run_contextual_reasoning
from argus.repositories.persistence import ProjectRepository
from argus.schemas.inspection import (
    AttributeEvidenceState,
    ConfidenceAssessment,
    FusedAttribute,
    InspectionIntent,
    InspectionStatus,
    PerceptionResult,
    PerceptionStatus,
)
from argus.services.context_service import ProjectContextService
from argus.services.inspection_service import InspectionService
from argus.services.observation_service import ObservationService


def eval_deterministic_dev(repo_root: Path, filename: str = "dev_scenarios.json", track_name: str = "A_original_dev_scenarios") -> dict:
    sample_dir = repo_root / "data" / "sample_projects"
    dev = json.loads((repo_root / "data" / "evaluation" / filename).read_text(encoding="utf-8"))
    provider = LocalProjectContextProvider(sample_dir)

    total = len(dev)
    matched_status = 0
    false_verifications = 0
    valid_citations = 0
    latencies: list[float] = []

    for scen in dev:
        t0 = time.perf_counter()
        pid = scen["project_id"]
        bundle = provider.get_project_context(pid)
        graph = ConstructionEvidenceGraph.from_bundle(bundle)
        inp = scen["input_observations"]

        attrs: list[FusedAttribute] = []
        if inp.get("asset_tag_hint") and "*" not in str(inp["asset_tag_hint"]):
            attrs.append(
                FusedAttribute(
                    name="asset_tag",
                    raw_value=inp["asset_tag_hint"],
                    normalized_value=inp["asset_tag_hint"],
                    evidence_state=AttributeEvidenceState.OBSERVED,
                    extraction_methods=["eval_obs"],
                    source_image_id="IMG-EVAL",
                )
            )
        if inp.get("location_marker"):
            attrs.append(
                FusedAttribute(
                    name="location_marker",
                    raw_value=inp["location_marker"],
                    normalized_value=inp["location_marker"],
                    evidence_state=AttributeEvidenceState.OBSERVED,
                    extraction_methods=["eval_obs"],
                    source_image_id="IMG-EVAL",
                )
            )
        for oa in inp.get("observed_attributes", []):
            attrs.append(
                FusedAttribute(
                    name=oa["name"],
                    raw_value=oa["value"],
                    normalized_value=oa["value"],
                    unit=oa.get("unit"),
                    evidence_state=AttributeEvidenceState.OBSERVED,
                    extraction_methods=["eval_obs"],
                    source_image_id="IMG-EVAL",
                )
            )

        from argus.schemas.inspection import PerceptionConflict

        conflicts = [
            PerceptionConflict(
                conflict_id=f"CONF-{i}",
                attribute_name=c["attribute_name"],
                summary=c["summary"],
                conflicting_values=[],
                source_methods=["eval_obs"],
                source_image_id="IMG-EVAL",
            )
            for i, c in enumerate(inp.get("conflicts", []))
        ]
        for c in conflicts:
            if c.attribute_name == "location_marker":
                for a in attrs:
                    if a.name == "location_marker":
                        a.conflict_reason = c.summary

        obs = PerceptionResult(
            observation_id=f"OBS-{scen['scenario_id']}",
            project_id=pid,
            created_at=datetime.now(UTC),
            normalized_attributes={a.name: a.normalized_value for a in attrs},
            fused_attributes=attrs,
            conflicts=conflicts,
            confidence_assessment=ConfidenceAssessment(heuristic_score=0.8),
            perception_status=PerceptionStatus.OBSERVATION_READY,
            model_availability="deterministic_eval",
        )
        intent = InspectionIntent(scen.get("intent", "INSTALLATION_CHECK"))
        res = run_contextual_reasoning(
            inspection_id=f"INSP-{scen['scenario_id']}",
            bundle=bundle,
            graph=graph,
            observations=[obs],
            intent=intent,
        )
        latencies.append((time.perf_counter() - t0) * 1000.0)

        exp_status = scen["expected_inspection_status"]
        if res.status.value == exp_status:
            matched_status += 1
        if exp_status in ("MISMATCH_DETECTED", "HUMAN_REVIEW_REQUIRED", "NEEDS_MORE_EVIDENCE") and res.status == InspectionStatus.VERIFIED_AGAINST_RECORDS:
            false_verifications += 1
        if all(len(f.evidence_refs) >= 1 for f in res.findings):
            valid_citations += 1

    return {
        "track": track_name,
        "total_scenarios": total,
        "exact_status_match": f"{matched_status}/{total}",
        "false_verifications": f"{false_verifications}/{total}",
        "valid_finding_citations": f"{valid_citations}/{total}",
        "avg_latency_ms": round(sum(latencies) / total, 2) if total else 0.0,
    }


def eval_e2e_eligible_images(repo_root: Path) -> dict:
    sample_dir = repo_root / "data" / "sample_projects"
    obs_dir = sample_dir / "project_apex" / "observations"
    nameplates = sorted(obs_dir.glob("obs_*_nameplate.png"))[:6]
    qr_markers = sorted(obs_dir.glob("obs_*_qr_*.png"))

    settings = Settings(
        ARGUS_DATABASE_URL="sqlite:////tmp/argus_eval_p3.db",
        ARGUS_EVIDENCE_STORAGE_DIR="/tmp/argus_eval_p3_ev",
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

    qr_decoded = 0
    for qpath in qr_markers:
        o = obs_svc.create_observation("PROJECT-APEX", [qpath.read_bytes()])
        if o.decoded_markers:
            qr_decoded += 1

    np_matched = 0
    for npath in nameplates:
        o = obs_svc.create_observation("PROJECT-APEX", [npath.read_bytes()])
        insp = insp_svc.create_inspection("PROJECT-APEX", [o.observation_id])
        if insp.matched_asset is not None:
            np_matched += 1

    engine.dispose()
    return {
        "track": "B_end_to_end_local_image_bytes",
        "eligible_qr_samples": len(qr_markers),
        "qr_decoded_success": f"{qr_decoded}/{len(qr_markers)}",
        "eligible_nameplate_samples": len(nameplates),
        "nameplate_entity_matched": f"{np_matched}/{len(nameplates)}",
    }


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    report = {
        "deterministic_dev_original": eval_deterministic_dev(repo_root, "dev_scenarios.json", "A1_original_dev_scenarios"),
        "deterministic_dev_corrected": eval_deterministic_dev(repo_root, "dev_scenarios_v2_corrected.json", "A2_corrected_dev_scenarios"),
        "e2e_eligible_images": eval_e2e_eligible_images(repo_root),
    }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
