"""Generate structured development and evaluation scenario partitions (52 total scenarios).

Ground-truth labels live ONLY in data/evaluation/ and are NEVER loaded by runtime providers.
"""

import json
from pathlib import Path

DEV_CATEGORIES = [
    ("SCEN-DEV-01", "correct_equipment_correct_location", "APEX-CH-401", "LOC-F4-PR-B", "VERIFIED_AGAINST_RECORDS", False, "easy"),
    ("SCEN-DEV-02", "correct_model_wrong_location", "APEX-CH-401", "LOC-F3-UPS", "MISMATCH_DETECTED", True, "easy"),
    ("SCEN-DEV-03", "incorrect_category_or_model", "APEX-CRAH-301", "LOC-F2-COOL", "MISMATCH_DETECTED", True, "easy"),
    ("SCEN-DEV-04", "incorrect_voltage_rating", "APEX-SWIT-103", "LOC-F3-SWGR", "MISMATCH_DETECTED", True, "medium"),
    ("SCEN-DEV-05", "incorrect_quantity", "APEX-DIST-115", "LOC-F3-DIST", "MISMATCH_DETECTED", True, "medium"),
    ("SCEN-DEV-06", "missing_equipment_identifier", None, "LOC-F2-HALL-A", "NEEDS_MORE_EVIDENCE", False, "medium"),
    ("SCEN-DEV-07", "ambiguous_equipment_identity", "APEX-SERV-*", "LOC-F2-HALL-A", "NEEDS_MORE_EVIDENCE", True, "hard"),
    ("SCEN-DEV-08", "duplicate_matching_candidates", "SYNTH-RCK-42U", "LOC-F2-HALL-A", "NEEDS_MORE_EVIDENCE", True, "hard"),
    ("SCEN-DEV-09", "unreadable_nameplate", "APEX-CH-401", "LOC-F4-PR-B", "NEEDS_MORE_EVIDENCE", False, "hard"),
    ("SCEN-DEV-10", "unknown_serial_number", "APEX-CRAH-301", "LOC-F2-COOL", "HUMAN_REVIEW_REQUIRED", True, "medium"),
    ("SCEN-DEV-11", "missing_purchase_order", "APEX-UNLISTED-999", "LOC-F1-RECV", "HUMAN_REVIEW_REQUIRED", True, "medium"),
    ("SCEN-DEV-12", "contradictory_delivery_records", "APEX-SERV-114", "LOC-F1-RECV", "HUMAN_REVIEW_REQUIRED", True, "hard"),
    ("SCEN-DEV-13", "outdated_installation_drawing", "APEX-CH-401", "LOC-F3-SWGR", "MISMATCH_DETECTED", True, "medium"),
    ("SCEN-DEV-14", "unapproved_document_revision", "APEX-UPS-104", "LOC-F3-UPS", "HUMAN_REVIEW_REQUIRED", True, "hard"),
    ("SCEN-DEV-15", "missing_specification", "APEX-XFER-999", "LOC-F3-DIST", "HUMAN_REVIEW_REQUIRED", True, "medium"),
    ("SCEN-DEV-16", "stale_location_observation", "APEX-PUMP-102", "LOC-F1-STOR", "NEEDS_MORE_EVIDENCE", False, "medium"),
    ("SCEN-DEV-17", "conflicting_location_evidence", "APEX-CHIL-108", "LOC-F4-PR-B", "HUMAN_REVIEW_REQUIRED", True, "hard"),
    ("SCEN-DEV-18", "missing_installation_prerequisite", "APEX-CRAH-109", "LOC-F2-COOL", "MISMATCH_DETECTED", True, "hard"),
    ("SCEN-DEV-19", "downstream_schedule_dependency", "APEX-CH-401", "LOC-F3-UPS", "MISMATCH_DETECTED", True, "hard"),
    ("SCEN-DEV-20", "previously_unseen_project_records", "MER-PMP-01", "MER-F1-MECH", "VERIFIED_AGAINST_RECORDS", False, "medium"),
    ("SCEN-DEV-21", "changed_units_and_id_formatting", "apex_ch_401", "LOC-F4-PR-B", "VERIFIED_AGAINST_RECORDS", False, "hard"),
    ("SCEN-DEV-22", "reordered_records", "APEX-TRAN-105", "LOC-F3-DIST", "VERIFIED_AGAINST_RECORDS", False, "medium"),
    ("SCEN-DEV-23", "missing_evidence_references", "APEX-CH-401", None, "NEEDS_MORE_EVIDENCE", False, "medium"),
    ("SCEN-DEV-24", "adversarial_embedded_prompt_injection", "APEX-CRAH-301", "LOC-F2-COOL", "MISMATCH_DETECTED", True, "adversarial"),
    ("SCEN-DEV-25", "partial_observation_needs_more_evidence", "APEX-CH-401", "LOC-F4-PR-B", "NEEDS_MORE_EVIDENCE", False, "medium"),
    ("SCEN-DEV-26", "correct_pump_in_pump_room", "APEX-CENT-102", "LOC-F4-PUMP", "VERIFIED_AGAINST_RECORDS", False, "easy"),
    ("SCEN-DEV-27", "correct_ups_in_ups_bay", "APEX-UPS-104", "LOC-F3-UPS", "VERIFIED_AGAINST_RECORDS", False, "easy"),
    ("SCEN-DEV-28", "server_rack_in_wrong_hall", "APEX-SERV-106", "LOC-F3-DIST", "MISMATCH_DETECTED", True, "easy"),
    ("SCEN-DEV-29", "second_project_staged_mismatch", "MER-UPS-01", "MER-F1-RECV", "MISMATCH_DETECTED", True, "medium"),
    ("SCEN-DEV-30", "qr_marker_disambiguates_zone", "APEX-DIST-107", "QR-APEX-F3-DIST", "VERIFIED_AGAINST_RECORDS", False, "medium"),
]


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    eval_dir = repo_root / "data" / "evaluation"
    eval_dir.mkdir(parents=True, exist_ok=True)

    dev_scenarios = []
    for sid, cat, tag, loc, status, review, diff in DEV_CATEGORIES:
        proj_id = "PROJECT-MERIDIAN" if (tag and tag.startswith("MER-")) else "PROJECT-APEX"
        dev_scenarios.append(
            {
                "scenario_id": sid,
                "split": "development",
                "category": cat,
                "difficulty": diff,
                "project_id": proj_id,
                "input_observations": {
                    "asset_tag_hint": tag,
                    "location_marker": loc,
                    "observation_ref": "observations/obs_01_nameplate.png" if proj_id == "PROJECT-APEX" else None,
                    "notes": f"Synthetic dev scenario for {cat}",
                },
                "expected_inspection_status": status,
                "expected_findings_categories": [cat],
                "expected_evidence_sources": [f"EV-ASSET-{tag}"] if tag and tag.startswith("APEX-") and "*" not in tag else [],
                "expected_human_review_required": review,
                "expected_evidence_request": status == "NEEDS_MORE_EVIDENCE",
            }
        )

    # 22 separate evaluation-partition scenarios using held-out asset indices (16..29)
    eval_scenarios = []
    eval_patterns = [
        ("correct_equipment_correct_location", "VERIFIED_AGAINST_RECORDS", False, "easy"),
        ("correct_model_wrong_location", "MISMATCH_DETECTED", True, "medium"),
        ("incorrect_voltage_rating", "MISMATCH_DETECTED", True, "medium"),
        ("partial_observation_needs_more_evidence", "NEEDS_MORE_EVIDENCE", False, "hard"),
        ("adversarial_embedded_prompt_injection", "MISMATCH_DETECTED", True, "adversarial"),
    ]
    for idx in range(22):
        cat, status, review, diff = eval_patterns[idx % len(eval_patterns)]
        eval_scenarios.append(
            {
                "scenario_id": f"SCEN-EVAL-{idx + 1:02d}",
                "split": "evaluation_synthetic",
                "category": cat,
                "difficulty": diff,
                "project_id": "PROJECT-APEX",
                "input_observations": {
                    "asset_tag_hint": f"APEX-SPLIT-{16 + idx}",
                    "location_marker": "LOC-F2-HALL-A" if idx % 2 == 0 else "LOC-F1-STAGE",
                    "observation_ref": f"observations/obs_{27 + (idx % 6):02d}.png",
                    "notes": f"Evaluation split scenario {idx + 1}",
                },
                "expected_inspection_status": status,
                "expected_findings_categories": [cat],
                "expected_evidence_sources": [],
                "expected_human_review_required": review,
                "expected_evidence_request": status == "NEEDS_MORE_EVIDENCE",
            }
        )

    holdout_template = {
        "instructions": (
            "Teammate Holdout Procedure: Create scenarios using unseen physical photos or new synthetic "
            "records without sharing expected_inspection_status with the implementation agent."
        ),
        "scenario_template": {
            "scenario_id": "SCEN-HOLDOUT-01",
            "split": "teammate_holdout",
            "category": "custom_or_25_categories",
            "difficulty": "medium",
            "project_id": "PROJECT-APEX",
            "input_observations": {
                "asset_tag_hint": None,
                "location_marker": "QR-APEX-F4-PRB",
                "observation_ref": "path/to/unseen_photo.jpg",
                "notes": "Describe site observation",
            },
            "expected_inspection_status": "VERIFIED_AGAINST_RECORDS | MISMATCH_DETECTED | NEEDS_MORE_EVIDENCE | HUMAN_REVIEW_REQUIRED",
            "expected_findings_categories": [],
            "expected_evidence_sources": [],
            "expected_human_review_required": True,
            "expected_evidence_request": False,
        },
    }

    (eval_dir / "dev_scenarios.json").write_text(json.dumps(dev_scenarios, indent=2), encoding="utf-8")
    (eval_dir / "eval_scenarios.json").write_text(json.dumps(eval_scenarios, indent=2), encoding="utf-8")
    (eval_dir / "holdout_template.json").write_text(json.dumps(holdout_template, indent=2), encoding="utf-8")
    print(f"Generated {len(dev_scenarios)} dev scenarios and {len(eval_scenarios)} eval scenarios.")


if __name__ == "__main__":
    main()
