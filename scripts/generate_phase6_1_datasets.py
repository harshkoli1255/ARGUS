"""Generate versioned Phase 6.1 diagnostic eval_scenarios_v2_corrected.json and generalization_regression_v6_1.json.

Preserves original dev_scenarios.json, dev_scenarios_v2_corrected.json, and eval_scenarios.json untouched.
"""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from argus.providers.local_provider import LocalProjectContextProvider


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    eval_dir = repo_root / "data" / "evaluation"
    provider = LocalProjectContextProvider(repo_root / "data" / "sample_projects")
    apex = provider.get_project_context("PROJECT-APEX")
    meridian = provider.get_project_context("PROJECT-MERIDIAN")

    # Assets in PROJECT-APEX without unresolved schedule prerequisites or unapproved electrical plans,
    # plus deliberate mismatch/abstention/escalation cases across real assets.
    blocked_assets = {
        a_id
        for act in apex.schedule_activities
        if act.status.upper() != "COMPLETED" and act.predecessor_ids
        for a_id in act.asset_ids
    }
    clean_apex = [
        a for a in apex.assets
        if a.asset_id not in blocked_assets
        and a.category.lower() not in {"ups", "switchgear", "transformer", "distribution cabinet"}
    ]
    if not clean_apex:
        clean_apex = apex.assets[:3]

    eval_v2 = []
    # 8 verified cases using real clean assets & full required observed_attributes
    for i in range(8):
        a = clean_apex[i % len(clean_apex)]
        spec = next((s for s in apex.specifications if s.spec_id == a.spec_id), None)
        obs_attrs = [{"name": "model_number", "value": a.model_number}, {"name": "category", "value": a.category}]
        if spec and "voltage_v" in spec.attributes:
            obs_attrs.append({"name": "voltage_v", "value": spec.attributes["voltage_v"], "unit": "V"})
        eval_v2.append({
            "scenario_id": f"SCEN-EVALV2-{i+1:02d}",
            "split": "evaluation_v2_corrected_diagnostic",
            "category": "correct_equipment_correct_location",
            "project_id": "PROJECT-APEX",
            "intent": "GENERAL_OBSERVATION" if a.asset_id in blocked_assets else "INSTALLATION_CHECK",
            "input_observations": {
                "asset_tag_hint": a.tag_number,
                "location_marker": a.planned_location_id,
                "observed_attributes": obs_attrs,
            },
            "expected_inspection_status": "VERIFIED_AGAINST_RECORDS",
        })

    # 6 location or spec mismatch cases
    for i in range(6):
        a = apex.assets[(i + 2) % len(apex.assets)]
        wrong_loc = next(l.location_id for l in apex.locations if l.location_id != a.planned_location_id)
        is_spec = i % 2 == 1
        obs_attrs = [
            {"name": "model_number", "value": "WRONG-MODEL-X" if is_spec else a.model_number},
            {"name": "category", "value": a.category},
        ]
        eval_v2.append({
            "scenario_id": f"SCEN-EVALV2-{9+i:02d}",
            "split": "evaluation_v2_corrected_diagnostic",
            "category": "spec_mismatch" if is_spec else "location_mismatch",
            "project_id": "PROJECT-APEX",
            "intent": "INSTALLATION_CHECK",
            "input_observations": {
                "asset_tag_hint": a.tag_number,
                "location_marker": a.planned_location_id if is_spec else wrong_loc,
                "observed_attributes": obs_attrs,
            },
            "expected_inspection_status": "MISMATCH_DETECTED",
        })

    # 4 appropriate abstention cases (missing model / unknown tag / missing location / unreadable)
    for i in range(4):
        tag = None if i == 0 else ("UNKNOWN-ASSET-888" if i == 1 else clean_apex[0].tag_number)
        loc = None if i == 2 else clean_apex[0].planned_location_id
        eval_v2.append({
            "scenario_id": f"SCEN-EVALV2-{15+i:02d}",
            "split": "evaluation_v2_corrected_diagnostic",
            "category": "appropriate_abstention",
            "project_id": "PROJECT-APEX",
            "intent": "INSTALLATION_CHECK",
            "input_observations": {
                "asset_tag_hint": tag,
                "location_marker": loc,
                "observed_attributes": [],
            },
            "expected_inspection_status": "NEEDS_MORE_EVIDENCE",
        })

    # 4 human review escalation cases (electrical unapproved doc / location conflict)
    elec_assets = [a for a in apex.assets if a.category.lower() in {"ups", "switchgear", "transformer", "distribution cabinet"}]
    for i in range(4):
        a = elec_assets[i % len(elec_assets)]
        use_conflict = i % 2 == 1
        eval_v2.append({
            "scenario_id": f"SCEN-EVALV2-{19+i:02d}",
            "split": "evaluation_v2_corrected_diagnostic",
            "category": "human_review_escalation",
            "project_id": "PROJECT-APEX",
            "intent": "GENERAL_OBSERVATION" if not use_conflict else "INSTALLATION_CHECK",
            "input_observations": {
                "asset_tag_hint": a.tag_number,
                "location_marker": a.planned_location_id,
                "observed_attributes": [{"name": "model_number", "value": a.model_number}],
                "conflicts": [{"attribute_name": "location_marker", "summary": "Conflicting QR markers"}] if use_conflict else [],
            },
            "expected_inspection_status": "HUMAN_REVIEW_REQUIRED",
        })

    (eval_dir / "eval_scenarios_v2_corrected.json").write_text(json.dumps(eval_v2, indent=2), encoding="utf-8")

    # 12 Developer-generated generalization regression cases across PROJECT-MERIDIAN & multiple intents
    mer_assets = meridian.assets
    gen_reg = []
    for idx, a in enumerate(mer_assets[:4]):
        gen_reg.append({
            "scenario_id": f"GEN-REG-{idx+1:02d}",
            "split": "developer_generalization_regression",
            "category": "general_observation_clean",
            "project_id": "PROJECT-MERIDIAN",
            "intent": "GENERAL_OBSERVATION",
            "input_observations": {
                "asset_tag_hint": a.tag_number,
                "location_marker": a.planned_location_id,
                "observed_attributes": [{"name": "model_number", "value": a.model_number}, {"name": "category", "value": a.category}],
            },
            "expected_inspection_status": "VERIFIED_AGAINST_RECORDS",
        })
    for idx, a in enumerate(mer_assets[:4]):
        gen_reg.append({
            "scenario_id": f"GEN-REG-{5+idx:02d}",
            "split": "developer_generalization_regression",
            "category": "storage_or_receiving_staged",
            "project_id": "PROJECT-MERIDIAN",
            "intent": "STORAGE_CHECK",
            "input_observations": {
                "asset_tag_hint": a.tag_number,
                "location_marker": "MER-F1-RECV",
                "observed_attributes": [{"name": "model_number", "value": a.model_number}],
            },
            "expected_inspection_status": "VERIFIED_AGAINST_RECORDS",
        })
    for idx, a in enumerate(mer_assets[:4]):
        gen_reg.append({
            "scenario_id": f"GEN-REG-{9+idx:02d}",
            "split": "developer_generalization_regression",
            "category": "model_mismatch_meridian",
            "project_id": "PROJECT-MERIDIAN",
            "intent": "INSTALLATION_CHECK",
            "input_observations": {
                "asset_tag_hint": a.tag_number,
                "location_marker": a.planned_location_id,
                "observed_attributes": [{"name": "model_number", "value": "BAD-MODEL-000"}],
            },
            "expected_inspection_status": "MISMATCH_DETECTED",
        })

    (eval_dir / "generalization_regression_v6_1.json").write_text(json.dumps(gen_reg, indent=2), encoding="utf-8")
    print(f"Generated eval_scenarios_v2_corrected.json ({len(eval_v2)}) and generalization_regression_v6_1.json ({len(gen_reg)})")


if __name__ == "__main__":
    main()
