# Independent Holdout Evaluation Guide

This guide enables a teammate or judge to prepare **15–30 genuinely independent test cases** (including new project records, equipment nameplates, QR markers, or smartphone photographs) without modifying ARGUS source code and without exposing ground-truth labels to the runtime system.

## 1. Strict Blindness & Anti-Leakage Rules
1. **Input-only runtime manifest:** `holdout_input_manifest.json` must contain ONLY observable inputs (`case_id`, `project_id`, `intent`, `image_paths`, `text_note`, `location_marker`, `asset_tag_hint`, `observed_attributes`).
2. **Never put answers in the manifest:** Do NOT include `expected_inspection_status`, `expected_finding_types`, `correct_asset_id`, or answer-disclosing `case_id` names (e.g., use `HOLD-001`, not `HOLD-WRONG-MODEL`).
3. **Separate ground-truth file:** Store `holdout_ground_truth.json` outside `backend/` and never pass it during prediction.

## 2. Two-Step Execution Workflow
### Step A — Run ARGUS Inference (Blind, Immutable Artifact)
```bash
cd backend
.venv/bin/python ../scripts/score_holdout.py predict \
  --manifest ../data/evaluation/holdout_input_manifest.example.json \
  --project-dir ../data/sample_projects \
  --out ../data/evaluation/artifacts/holdout_predictions.json
```

### Step B — Score Saved Predictions Against Ground Truth
```bash
cd backend
.venv/bin/python ../scripts/score_holdout.py score \
  --predictions ../data/evaluation/artifacts/holdout_predictions.json \
  --ground-truth /path/to/holdout_ground_truth.json \
  --out ../data/evaluation/artifacts/holdout_scores.json
```

> **Note:** Once a holdout set is scored and its errors are inspected for tuning, it must be re-labeled as a development set rather than untouched independent holdout.
