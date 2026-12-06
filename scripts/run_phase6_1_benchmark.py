"""Phase 6.1 post-fix benchmark runner across all 5 partitions (A, B, C-orig, C-v2, Gen-Reg)."""

import hashlib
import json
import statistics
import sys
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from argus.evidence.graph import ConstructionEvidenceGraph
from argus.providers.local_provider import LocalProjectContextProvider
from argus.reasoning.decision_engine import run_contextual_reasoning
from argus.schemas.inspection import (
    AttributeEvidenceState,
    ConfidenceAssessment,
    FusedAttribute,
    InspectionIntent,
    InspectionStatus,
    PerceptionConflict,
    PerceptionResult,
    PerceptionStatus,
)


def _pct(vals: list[float], p: float) -> float:
    if not vals:
        return 0.0
    idx = min(len(vals) - 1, max(0, int(round((p / 100.0) * (len(vals) - 1)))))
    return round(vals[idx], 3)


def eval_dataset(repo_root: Path, filename: str, label: str) -> dict:
    sample_dir = repo_root / "data" / "sample_projects"
    path = repo_root / "data" / "evaluation" / filename
    scenarios = json.loads(path.read_text(encoding="utf-8"))
    provider = LocalProjectContextProvider(sample_dir)

    total = len(scenarios)
    exact = 0
    false_verif = 0
    non_verif = 0
    exp_verif = 0
    correct_verif = 0
    exp_abstain = 0
    correct_abstain = 0
    excessive_abstain = 0
    valid_cites = 0
    cm = Counter()
    latencies: list[float] = []

    for scen in scenarios:
        t0 = time.perf_counter()
        pid = scen["project_id"]
        bundle = provider.get_project_context(pid)
        graph = ConstructionEvidenceGraph.from_bundle(bundle)
        inp = scen["input_observations"]

        attrs: list[FusedAttribute] = []
        if inp.get("asset_tag_hint") and "*" not in str(inp["asset_tag_hint"]):
            attrs.append(FusedAttribute(name="asset_tag", raw_value=inp["asset_tag_hint"], normalized_value=inp["asset_tag_hint"], evidence_state=AttributeEvidenceState.OBSERVED, extraction_methods=["eval_obs"], source_image_id="IMG-EVAL"))
        if inp.get("location_marker"):
            attrs.append(FusedAttribute(name="location_marker", raw_value=inp["location_marker"], normalized_value=inp["location_marker"], evidence_state=AttributeEvidenceState.OBSERVED, extraction_methods=["eval_obs"], source_image_id="IMG-EVAL"))
        for oa in inp.get("observed_attributes", []):
            attrs.append(FusedAttribute(name=oa["name"], raw_value=oa["value"], normalized_value=oa["value"], unit=oa.get("unit"), evidence_state=AttributeEvidenceState.OBSERVED, extraction_methods=["eval_obs"], source_image_id="IMG-EVAL"))
        conflicts = [PerceptionConflict(conflict_id=f"CONF-{i}", attribute_name=c["attribute_name"], summary=c["summary"], conflicting_values=[], source_methods=["eval_obs"], source_image_id="IMG-EVAL") for i, c in enumerate(inp.get("conflicts", []))]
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
            confidence_assessment=ConfidenceAssessment(heuristic_score=0.85),
            perception_status=PerceptionStatus.OBSERVATION_READY,
            model_availability="deterministic_eval",
        )
        intent = InspectionIntent(scen.get("intent", "INSTALLATION_CHECK"))
        res = run_contextual_reasoning(f"INSP-{scen['scenario_id']}", bundle, graph, [obs], intent=intent)
        latencies.append((time.perf_counter() - t0) * 1000.0)

        exp = scen["expected_inspection_status"]
        act = res.status.value
        cm[(exp, act)] += 1
        if act == exp:
            exact += 1
        if exp == InspectionStatus.VERIFIED_AGAINST_RECORDS.value:
            exp_verif += 1
            if act == exp:
                correct_verif += 1
            elif act == InspectionStatus.NEEDS_MORE_EVIDENCE.value:
                excessive_abstain += 1
        else:
            non_verif += 1
            if act == InspectionStatus.VERIFIED_AGAINST_RECORDS.value:
                false_verif += 1
        if exp in (InspectionStatus.NEEDS_MORE_EVIDENCE.value, InspectionStatus.HUMAN_REVIEW_REQUIRED.value):
            exp_abstain += 1
            if act in (InspectionStatus.NEEDS_MORE_EVIDENCE.value, InspectionStatus.HUMAN_REVIEW_REQUIRED.value):
                correct_abstain += 1
        if all(len(f.evidence_refs) >= 1 for f in res.findings):
            valid_cites += 1

    sl = sorted(latencies)
    return {
        "partition": label,
        "dataset_file": filename,
        "dataset_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "total": total,
        "exact_match": f"{exact}/{total}",
        "exact_accuracy": round(exact / max(1, total), 4),
        "false_verifications": f"{false_verif}/{non_verif}",
        "correct_verifiable_coverage": f"{correct_verif}/{exp_verif}",
        "appropriate_abstention": f"{correct_abstain}/{exp_abstain}",
        "excessive_abstention_on_verifiable": excessive_abstain,
        "valid_citations": f"{valid_cites}/{total}",
        "latency_median_ms": round(statistics.median(sl), 3),
        "latency_p95_ms": _pct(sl, 95),
        "confusion_matrix": {f"{k[0]}->{k[1]}": v for k, v in cm.items()},
    }


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    results = {
        "protocol_version": "argus-eval-v6.1",
        "generated_at": datetime.now(UTC).isoformat(),
        "partitions": [
            eval_dataset(repo_root, "dev_scenarios.json", "A_original_dev"),
            eval_dataset(repo_root, "dev_scenarios_v2_corrected.json", "B_corrected_dev"),
            eval_dataset(repo_root, "eval_scenarios.json", "C_original_eval_preserved"),
            eval_dataset(repo_root, "eval_scenarios_v2_corrected.json", "C2_corrected_eval_diagnostic"),
            eval_dataset(repo_root, "generalization_regression_v6_1.json", "G_developer_generalization_regression"),
        ],
    }
    out_p = repo_root / "data" / "evaluation" / "artifacts" / "phase6_1_benchmark_results.json"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
