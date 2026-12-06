"""Phase 6 reproducible benchmark & controlled comparative evaluation script.

Evaluates:
1. Partition A: dev_scenarios.json (n=30, original preserved)
2. Partition B: dev_scenarios_v2_corrected.json (n=30)
3. Partition C: eval_scenarios.json (n=22)
4. Controlled Comparative Benchmark (Configs A, B, C, D) on a common eligible image subset.
"""

import argparse
import hashlib
import json
import statistics
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

from google import genai
from google.genai import types
from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from argus.core.config import Settings
from argus.core.database import create_db_engine, init_db, make_session_factory
from argus.evidence.graph import ConstructionEvidenceGraph
from argus.providers.gemini_provider import estimate_cost_usd
from argus.providers.local_provider import LocalProjectContextProvider
from argus.reasoning.context_retrieval import retrieve_focused_context
from argus.reasoning.decision_engine import run_contextual_reasoning
from argus.reasoning.entity_resolution import get_asset_by_id, resolve_entity
from argus.repositories.persistence import ProjectRepository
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
from argus.services.context_service import ProjectContextService
from argus.services.inspection_service import InspectionService
from argus.services.investigation_service import InvestigationService
from argus.services.observation_service import ObservationService
from argus.services.review_service import ReviewService


class BaselineInspectionOutput(BaseModel):
    inspection_status: InspectionStatus
    matched_asset_id: str | None = None
    summary: str
    cited_record_ids: list[str] = []


def _percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = min(len(sorted_vals) - 1, max(0, int(round((pct / 100.0) * (len(sorted_vals) - 1)))))
    return round(sorted_vals[idx], 3)


def eval_partition(repo_root: Path, filename: str, partition_label: str) -> dict:
    sample_dir = repo_root / "data" / "sample_projects"
    path = repo_root / "data" / "evaluation" / filename
    scenarios = json.loads(path.read_text(encoding="utf-8"))
    provider = LocalProjectContextProvider(sample_dir)

    total = len(scenarios)
    exact_match = 0
    false_verif = 0
    non_verif_total = 0
    expected_abstain = 0
    correct_abstain = 0
    valid_citations = 0
    latencies: list[float] = []

    for scen in scenarios:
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
            exact_match += 1
        if exp_status != InspectionStatus.VERIFIED_AGAINST_RECORDS.value:
            non_verif_total += 1
            if res.status == InspectionStatus.VERIFIED_AGAINST_RECORDS:
                false_verif += 1
        if exp_status in (InspectionStatus.NEEDS_MORE_EVIDENCE.value, InspectionStatus.HUMAN_REVIEW_REQUIRED.value):
            expected_abstain += 1
            if res.status.value in (InspectionStatus.NEEDS_MORE_EVIDENCE.value, InspectionStatus.HUMAN_REVIEW_REQUIRED.value):
                correct_abstain += 1
        if all(len(f.evidence_refs) >= 1 for f in res.findings):
            valid_citations += 1

    sorted_lat = sorted(latencies)
    return {
        "partition": partition_label,
        "dataset_file": filename,
        "dataset_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "total_scenarios": total,
        "exact_status_match": exact_match,
        "exact_status_accuracy": round(exact_match / max(1, total), 4),
        "false_verifications": false_verif,
        "non_verified_denominator": non_verif_total,
        "false_verification_rate_among_non_verified": round(false_verif / max(1, non_verif_total), 4),
        "appropriate_abstention_numerator": correct_abstain,
        "appropriate_abstention_denominator": expected_abstain,
        "appropriate_abstention_rate": round(correct_abstain / max(1, expected_abstain), 4),
        "valid_finding_citations": f"{valid_citations}/{total}",
        "latency_mean_ms": round(statistics.mean(sorted_lat), 3),
        "latency_median_ms": round(statistics.median(sorted_lat), 3),
        "latency_p95_ms": _percentile(sorted_lat, 95),
        "latency_max_ms": round(max(sorted_lat), 3),
    }


def _call_gemini_baseline(
    client: genai.Client,
    model: str,
    img_bytes: bytes,
    prompt: str,
) -> tuple[BaselineInspectionOutput | None, int, int, float, str | None]:
    t0 = time.perf_counter()
    try:
        resp = client.models.generate_content(
            model=model,
            contents=[
                types.Part.from_bytes(data=img_bytes, mime_type="image/png"),
                prompt,
            ],
            config=types.GenerateContentConfig(
                temperature=0.0,
                max_output_tokens=1024,
                response_mime_type="application/json",
                response_schema=BaselineInspectionOutput,
            ),
        )
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        usage = resp.usage_metadata
        in_tok = int(getattr(usage, "prompt_token_count", 0) or 0)
        out_tok = int(getattr(usage, "candidates_token_count", 0) or 0)
        parsed = BaselineInspectionOutput.model_validate_json(resp.text or "{}")
        return parsed, in_tok, out_tok, latency_ms, None
    except Exception as exc:
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return None, 0, 0, latency_ms, f"{type(exc).__name__}: {str(exc)[:160]}"


def run_comparative_benchmark(repo_root: Path, max_gemini_calls: int) -> dict:
    """Compare Configs A, B, C, D on 6 identical eligible image cases."""
    sample_dir = repo_root / "data" / "sample_projects"
    provider = LocalProjectContextProvider(sample_dir)
    bundle = provider.get_project_context("PROJECT-APEX")
    obs_dir = sample_dir / "project_apex" / "observations"

    # 6 common eligible image cases from PROJECT-APEX (covering nameplate, mismatch, QR, blurred)
    cases = [
        {
            "case_id": "CMP-01",
            "image_file": "obs_01_nameplate.png",
            "intent": InspectionIntent.INSTALLATION_CHECK,
            "location_marker": "LOC-F4-PR-A",
            "expected_status": InspectionStatus.MISMATCH_DETECTED.value,
            "notes": "Chiller nameplate vs unresolved schedule prerequisite or spec",
        },
        {
            "case_id": "CMP-02",
            "image_file": "obs_02_nameplate.png",
            "intent": InspectionIntent.INSTALLATION_CHECK,
            "location_marker": "LOC-F4-PR-B",
            "expected_status": InspectionStatus.MISMATCH_DETECTED.value,
            "notes": "Nameplate check in Plant Room B",
        },
        {
            "case_id": "CMP-03",
            "image_file": "obs_05_nameplate.png",
            "intent": InspectionIntent.INSTALLATION_CHECK,
            "location_marker": "LOC-F3-DIST",
            "expected_status": InspectionStatus.MISMATCH_DETECTED.value,
            "notes": "Electrical nameplate check",
        },
        {
            "case_id": "CMP-04",
            "image_file": "obs_22_qr_asset.png",
            "intent": InspectionIntent.INSTALLATION_CHECK,
            "location_marker": "LOC-F2-COOL",
            "expected_status": InspectionStatus.NEEDS_MORE_EVIDENCE.value,
            "notes": "QR-only observation without model_number under INSTALLATION_CHECK",
        },
        {
            "case_id": "CMP-05",
            "image_file": "obs_24_delivery_label.png",
            "intent": InspectionIntent.DELIVERY_RECEIVING,
            "location_marker": "LOC-F1-RECV",
            "expected_status": InspectionStatus.NEEDS_MORE_EVIDENCE.value,
            "notes": "Delivery label check",
        },
        {
            "case_id": "CMP-06",
            "image_file": "obs_27_blurred.png",
            "intent": InspectionIntent.INSTALLATION_CHECK,
            "location_marker": "LOC-F1-RECV",
            "expected_status": InspectionStatus.NEEDS_MORE_EVIDENCE.value,
            "notes": "Blurred nameplate must abstain cleanly",
        },
    ]

    settings_env = Settings(_env_file=str(repo_root / ".env"))
    gemini_ok = settings_env.gemini_configured
    client = (
        genai.Client(
            api_key=settings_env.gemini_api_key,
            http_options=types.HttpOptions(timeout=int(settings_env.gemini_timeout_seconds * 1000)),
        )
        if gemini_ok
        else None
    )

    # Precompute full project summary text for Config A
    compact_records = {
        "assets": [
            {
                "asset_id": a.asset_id,
                "tag_number": a.tag_number,
                "category": a.category,
                "model_number": a.model_number,
                "serial_number": a.serial_number,
                "planned_location_id": a.planned_location_id,
            }
            for a in bundle.assets
        ],
        "locations": [l.model_dump() for l in bundle.locations],
        "documents": [
            {"document_id": d.document_id, "doc_type": d.doc_type, "revisions": [r.model_dump() for r in d.revisions]}
            for d in bundle.documents
        ],
    }

    gemini_calls_used = 0
    results_by_cfg: dict[str, dict] = {
        "A_gemini_only": {"cases": [], "total_input_tokens": 0, "total_output_tokens": 0, "total_cost_usd": 0.0, "errors": 0},
        "B_gemini_with_retrieval": {"cases": [], "total_input_tokens": 0, "total_output_tokens": 0, "total_cost_usd": 0.0, "errors": 0},
        "C_local_deterministic_argus": {"cases": [], "total_input_tokens": 0, "total_output_tokens": 0, "total_cost_usd": 0.0, "errors": 0},
        "D_full_argus": {"cases": [], "total_input_tokens": 0, "total_output_tokens": 0, "total_cost_usd": 0.0, "errors": 0},
    }

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for cfg_key, use_gemini in [("C_local_deterministic_argus", False), ("D_full_argus", True)]:
            s_cfg = Settings(
                ARGUS_DATABASE_URL=f"sqlite:///{tmp_path / f'{cfg_key}.db'}",
                ARGUS_EVIDENCE_STORAGE_DIR=tmp_path / f"ev_{cfg_key}",
                ARGUS_PROJECT_DATA_DIR=sample_dir,
                GEMINI_API_KEY=settings_env.gemini_api_key if (use_gemini and gemini_ok) else "",
            )
            eng = create_db_engine(s_cfg.database_url)
            init_db(eng)
            sf = make_session_factory(eng)
            ctx_svc = ProjectContextService(provider)
            with sf() as ses:
                for p in ctx_svc.list_projects():
                    ProjectRepository(ses).upsert(p)
            obs_svc = ObservationService(s_cfg, sf, ctx_svc)
            insp_svc = InspectionService(sf, ctx_svc, obs_svc)
            rev_svc = ReviewService(sf)
            orch = InvestigationService(sf, ctx_svc, obs_svc, insp_svc, rev_svc)

            for c in cases:
                if use_gemini and gemini_calls_used >= max_gemini_calls:
                    results_by_cfg[cfg_key]["cases"].append({"case_id": c["case_id"], "status": "SKIPPED_BUDGET"})
                    continue
                img_bytes = (obs_dir / c["image_file"]).read_bytes()
                t0 = time.perf_counter()
                if use_gemini:
                    gemini_calls_used += 1
                    run_rec = orch.start_investigation(
                        "PROJECT-APEX",
                        intent=c["intent"],
                        image_payloads=[img_bytes],
                        location_marker=c["location_marker"],
                    )
                    status_val = run_rec.inspection_result.status.value if run_rec.inspection_result else run_rec.state.value
                    in_tok = run_rec.budget_used.total_tokens
                    out_tok = 0
                else:
                    obs = obs_svc.create_observation("PROJECT-APEX", [img_bytes], location_marker=c["location_marker"])
                    res = insp_svc.create_inspection("PROJECT-APEX", [obs.observation_id], intent=c["intent"])
                    status_val = res.status.value
                    in_tok = 0
                    out_tok = 0
                lat_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                results_by_cfg[cfg_key]["cases"].append({
                    "case_id": c["case_id"],
                    "predicted_status": status_val,
                    "latency_ms": lat_ms,
                    "input_tokens": in_tok,
                    "output_tokens": out_tok,
                })
            eng.dispose()

        # Run Config A and B if Gemini client is configured and budget permits
        for c in cases:
            img_bytes = (obs_dir / c["image_file"]).read_bytes()

            # Config A: Gemini-only with project records
            if client and gemini_calls_used < max_gemini_calls:
                gemini_calls_used += 1
                prompt_a = (
                    f"You are inspecting a construction equipment photo for intent={c['intent'].value} "
                    f"at observed location_marker={c['location_marker']}.\n"
                    f"Project records JSON:\n{json.dumps(compact_records)[:12000]}\n"
                    "Return BaselineInspectionOutput JSON."
                )
                parsed_a, in_a, out_a, lat_a, err_a = _call_gemini_baseline(client, settings_env.gemini_model, img_bytes, prompt_a)
                cost_a = estimate_cost_usd(settings_env.gemini_model, in_a, out_a)
                results_by_cfg["A_gemini_only"]["total_input_tokens"] += in_a
                results_by_cfg["A_gemini_only"]["total_output_tokens"] += out_a
                results_by_cfg["A_gemini_only"]["total_cost_usd"] = round(results_by_cfg["A_gemini_only"]["total_cost_usd"] + cost_a, 8)
                if err_a:
                    results_by_cfg["A_gemini_only"]["errors"] += 1
                results_by_cfg["A_gemini_only"]["cases"].append({
                    "case_id": c["case_id"],
                    "predicted_status": parsed_a.inspection_status.value if parsed_a else "ERROR",
                    "latency_ms": lat_a,
                    "input_tokens": in_a,
                    "output_tokens": out_a,
                    "estimated_cost_usd": cost_a,
                    "error": err_a,
                })
            else:
                results_by_cfg["A_gemini_only"]["cases"].append({"case_id": c["case_id"], "predicted_status": "SKIPPED_NO_BUDGET_OR_KEY"})

            # Config B: Gemini + focused document retrieval
            if client and gemini_calls_used < max_gemini_calls:
                gemini_calls_used += 1
                # Retrieve focused context using local asset hint if any
                tag_guess = "APEX-CH-401" if "01" in c["image_file"] else None
                asset = next((a for a in bundle.assets if a.tag_number == tag_guess), bundle.assets[0])
                focused = retrieve_focused_context(bundle, asset)
                focused_json = {
                    "asset": focused.asset.model_dump() if focused.asset else None,
                    "spec": focused.specification.model_dump() if focused.specification else None,
                    "documents": [d.model_dump() for d in focused.documents],
                    "schedule_activities": [s.model_dump() for s in focused.schedule_activities],
                }
                prompt_b = (
                    f"You are inspecting a construction equipment photo for intent={c['intent'].value} "
                    f"at observed location_marker={c['location_marker']}.\n"
                    f"Retrieved focused asset & document context:\n{json.dumps(focused_json)[:12000]}\n"
                    "Return BaselineInspectionOutput JSON."
                )
                parsed_b, in_b, out_b, lat_b, err_b = _call_gemini_baseline(client, settings_env.gemini_model, img_bytes, prompt_b)
                cost_b = estimate_cost_usd(settings_env.gemini_model, in_b, out_b)
                results_by_cfg["B_gemini_with_retrieval"]["total_input_tokens"] += in_b
                results_by_cfg["B_gemini_with_retrieval"]["total_output_tokens"] += out_b
                results_by_cfg["B_gemini_with_retrieval"]["total_cost_usd"] = round(results_by_cfg["B_gemini_with_retrieval"]["total_cost_usd"] + cost_b, 8)
                if err_b:
                    results_by_cfg["B_gemini_with_retrieval"]["errors"] += 1
                results_by_cfg["B_gemini_with_retrieval"]["cases"].append({
                    "case_id": c["case_id"],
                    "predicted_status": parsed_b.inspection_status.value if parsed_b else "ERROR",
                    "latency_ms": lat_b,
                    "input_tokens": in_b,
                    "output_tokens": out_b,
                    "estimated_cost_usd": cost_b,
                    "error": err_b,
                })
            else:
                results_by_cfg["B_gemini_with_retrieval"]["cases"].append({"case_id": c["case_id"], "predicted_status": "SKIPPED_NO_BUDGET_OR_KEY"})

    return {
        "common_sample_count": len(cases),
        "gemini_model": settings_env.gemini_model,
        "gemini_configured": gemini_ok,
        "gemini_calls_used": gemini_calls_used,
        "max_gemini_calls_budget": max_gemini_calls,
        "configurations": results_by_cfg,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="ARGUS Phase 6 Benchmark Runner")
    parser.add_argument("--max-gemini-calls", type=int, default=18)
    parser.add_argument("--out", type=Path, default=Path("data/evaluation/artifacts/phase6_benchmark_results.json"))
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[1]
    partitions = [
        eval_partition(repo_root, "dev_scenarios.json", "A_original_dev"),
        eval_partition(repo_root, "dev_scenarios_v2_corrected.json", "B_corrected_dev"),
        eval_partition(repo_root, "eval_scenarios.json", "C_eval_partition"),
    ]
    comparative = run_comparative_benchmark(repo_root, max_gemini_calls=args.max_gemini_calls)

    report = {
        "protocol_version": "argus-eval-v6.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "partitions": partitions,
        "comparative_benchmark": comparative,
    }
    out_p = args.out if args.out.is_absolute() else repo_root / args.out
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
