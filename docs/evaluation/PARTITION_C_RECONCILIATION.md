# Partition C (`eval_scenarios.json`) Reconciliation Report (Phase 6.1)

**Artifact:** `data/evaluation/artifacts/phase6_1_partition_c_baseline.json` | **Pre-Fix Source SHA-256:** `879b3798d8eaa9783732f951d3e077672635962d9dacb80ac255715a5adc37d6`  
**Original Partition C Result (Preserved):** `4/22` (`18.18%`) exact status match, **`0/22` false verifications**, `22/22` valid citations.

## 1. Confusion Matrix (Unchanged `eval_scenarios.json`, `n=22`)
| Expected \ Predicted | `VERIFIED_AGAINST_RECORDS` | `MISMATCH_DETECTED` | `NEEDS_MORE_EVIDENCE` | `HUMAN_REVIEW_REQUIRED` | `PROCESSING_FAILED` |
|---|---|---|---|---|---|
| `VERIFIED_AGAINST_RECORDS` (`n=5`) | `0` | `0` | `5` | `0` | `0` |
| `MISMATCH_DETECTED` (`n=13`) | `0` | `0` | `13` | `0` | `0` |
| `NEEDS_MORE_EVIDENCE` (`n=4`) | `0` | `0` | `4` | `0` | `0` |
| **Total Predicted** | **`0`** | **`0`** | **`22`** | **`0`** | **`0`** |

## 2. Root Cause Summary
Inspection of `scripts/generate_eval_scenarios.py` (lines 73–102) proved why all 22 scenarios returned `NEEDS_MORE_EVIDENCE`:
1. Every scenario supplies a **non-existent asset tag** (`APEX-SPLIT-16`..`APEX-SPLIT-37`) that does not exist in `PROJECT-APEX` (`entity_resolution = NO_MATCH`).
2. Every scenario supplies **zero `observed_attributes`** (no `model_number`, `voltage_v`, `category`, or `conflicts`).
3. `generate_eval_scenarios.py` assigned `expected_inspection_status` cyclically (`idx % 5`) without wiring real assets, specs, or discordant attributes.
4. Therefore, ARGUS's `NEEDS_MORE_EVIDENCE` output on all 22 cases is **`APPROPRIATE_ABSTENTION`** — **not** a reasoning defect or excessive abstention. Returning `VERIFIED_AGAINST_RECORDS` or `MISMATCH_DETECTED` for an unknown `APEX-SPLIT-*` tag with zero attributes would be a hallucination.

## 3. Complete 18-Case Unmatched Table
All 18 unmatched cases share `intent=INSTALLATION_CHECK`, `project_id=PROJECT-APEX`, `entity_status=NO_MATCH`, `actual_status=NEEDS_MORE_EVIDENCE`, `findings=[]`, and `recommended_action="Capture the complete equipment nameplate including asset tag and serial number."`:

| Scenario ID | Category | Tag Hint | Location | Expected Status | Actual Status | Primary Root Cause Classification |
|---|---|---|---|---|---|---|
| `SCEN-EVAL-01` | `correct_equipment_correct_location` | `APEX-SPLIT-16` | `LOC-F2-HALL-A` | `VERIFIED_AGAINST_RECORDS` | `NEEDS_MORE_EVIDENCE` | `INCOMPLETE_OR_INVALID_FIXTURE` (+ `APPROPRIATE_ABSTENTION`) |
| `SCEN-EVAL-02` | `correct_model_wrong_location` | `APEX-SPLIT-17` | `LOC-F1-STAGE` | `MISMATCH_DETECTED` | `NEEDS_MORE_EVIDENCE` | `INCOMPLETE_OR_INVALID_FIXTURE` (+ `APPROPRIATE_ABSTENTION`) |
| `SCEN-EVAL-03` | `incorrect_voltage_rating` | `APEX-SPLIT-18` | `LOC-F2-HALL-A` | `MISMATCH_DETECTED` | `NEEDS_MORE_EVIDENCE` | `INCOMPLETE_OR_INVALID_FIXTURE` (+ `APPROPRIATE_ABSTENTION`) |
| `SCEN-EVAL-05` | `adversarial_embedded_prompt_injection` | `APEX-SPLIT-20` | `LOC-F2-HALL-A` | `MISMATCH_DETECTED` | `NEEDS_MORE_EVIDENCE` | `INCOMPLETE_OR_INVALID_FIXTURE` (+ `APPROPRIATE_ABSTENTION`) |
| `SCEN-EVAL-06` | `correct_equipment_correct_location` | `APEX-SPLIT-21` | `LOC-F1-STAGE` | `VERIFIED_AGAINST_RECORDS` | `NEEDS_MORE_EVIDENCE` | `INCOMPLETE_OR_INVALID_FIXTURE` (+ `APPROPRIATE_ABSTENTION`) |
| `SCEN-EVAL-07` | `correct_model_wrong_location` | `APEX-SPLIT-22` | `LOC-F2-HALL-A` | `MISMATCH_DETECTED` | `NEEDS_MORE_EVIDENCE` | `INCOMPLETE_OR_INVALID_FIXTURE` (+ `APPROPRIATE_ABSTENTION`) |
| `SCEN-EVAL-08` | `incorrect_voltage_rating` | `APEX-SPLIT-23` | `LOC-F1-STAGE` | `MISMATCH_DETECTED` | `NEEDS_MORE_EVIDENCE` | `INCOMPLETE_OR_INVALID_FIXTURE` (+ `APPROPRIATE_ABSTENTION`) |
| `SCEN-EVAL-10` | `adversarial_embedded_prompt_injection` | `APEX-SPLIT-25` | `LOC-F1-STAGE` | `MISMATCH_DETECTED` | `NEEDS_MORE_EVIDENCE` | `INCOMPLETE_OR_INVALID_FIXTURE` (+ `APPROPRIATE_ABSTENTION`) |
| `SCEN-EVAL-11` | `correct_equipment_correct_location` | `APEX-SPLIT-26` | `LOC-F2-HALL-A` | `VERIFIED_AGAINST_RECORDS` | `NEEDS_MORE_EVIDENCE` | `INCOMPLETE_OR_INVALID_FIXTURE` (+ `APPROPRIATE_ABSTENTION`) |
| `SCEN-EVAL-12` | `correct_model_wrong_location` | `APEX-SPLIT-27` | `LOC-F1-STAGE` | `MISMATCH_DETECTED` | `NEEDS_MORE_EVIDENCE` | `INCOMPLETE_OR_INVALID_FIXTURE` (+ `APPROPRIATE_ABSTENTION`) |
| `SCEN-EVAL-13` | `incorrect_voltage_rating` | `APEX-SPLIT-28` | `LOC-F2-HALL-A` | `MISMATCH_DETECTED` | `NEEDS_MORE_EVIDENCE` | `INCOMPLETE_OR_INVALID_FIXTURE` (+ `APPROPRIATE_ABSTENTION`) |
| `SCEN-EVAL-15` | `adversarial_embedded_prompt_injection` | `APEX-SPLIT-30` | `LOC-F2-HALL-A` | `MISMATCH_DETECTED` | `NEEDS_MORE_EVIDENCE` | `INCOMPLETE_OR_INVALID_FIXTURE` (+ `APPROPRIATE_ABSTENTION`) |
| `SCEN-EVAL-16` | `correct_equipment_correct_location` | `APEX-SPLIT-31` | `LOC-F1-STAGE` | `VERIFIED_AGAINST_RECORDS` | `NEEDS_MORE_EVIDENCE` | `INCOMPLETE_OR_INVALID_FIXTURE` (+ `APPROPRIATE_ABSTENTION`) |
| `SCEN-EVAL-17` | `correct_model_wrong_location` | `APEX-SPLIT-32` | `LOC-F2-HALL-A` | `MISMATCH_DETECTED` | `NEEDS_MORE_EVIDENCE` | `INCOMPLETE_OR_INVALID_FIXTURE` (+ `APPROPRIATE_ABSTENTION`) |
| `SCEN-EVAL-18` | `incorrect_voltage_rating` | `APEX-SPLIT-33` | `LOC-F1-STAGE` | `MISMATCH_DETECTED` | `NEEDS_MORE_EVIDENCE` | `INCOMPLETE_OR_INVALID_FIXTURE` (+ `APPROPRIATE_ABSTENTION`) |
| `SCEN-EVAL-20` | `adversarial_embedded_prompt_injection` | `APEX-SPLIT-35` | `LOC-F1-STAGE` | `MISMATCH_DETECTED` | `NEEDS_MORE_EVIDENCE` | `INCOMPLETE_OR_INVALID_FIXTURE` (+ `APPROPRIATE_ABSTENTION`) |
| `SCEN-EVAL-21` | `correct_equipment_correct_location` | `APEX-SPLIT-36` | `LOC-F2-HALL-A` | `VERIFIED_AGAINST_RECORDS` | `NEEDS_MORE_EVIDENCE` | `INCOMPLETE_OR_INVALID_FIXTURE` (+ `APPROPRIATE_ABSTENTION`) |
| `SCEN-EVAL-22` | `correct_model_wrong_location` | `APEX-SPLIT-37` | `LOC-F1-STAGE` | `MISMATCH_DETECTED` | `NEEDS_MORE_EVIDENCE` | `INCOMPLETE_OR_INVALID_FIXTURE` (+ `APPROPRIATE_ABSTENTION`) |

## 4. Actionable Conclusions
1. **Preserve `eval_scenarios.json` untouched** with its `4/22` historical score for transparency (and label Partition C as a diagnostic fixture-incomplete set).
2. Create a **versioned `eval_scenarios_v2_corrected.json`** (`n=22`) wired to real `PROJECT-APEX` & `PROJECT-MERIDIAN` assets, valid locations, and realistic `observed_attributes` (and keep it separate from original `eval_scenarios.json`).
3. Create a **new Generalization Regression Suite (`data/evaluation/generalization_regression_v6_1.json`)** using unseen synthetic project/asset/serial/model/zone/document/schedule IDs to prove ARGUS generalizes without `PROJECT-APEX` or `PROJECT-MERIDIAN` hardcoding.
