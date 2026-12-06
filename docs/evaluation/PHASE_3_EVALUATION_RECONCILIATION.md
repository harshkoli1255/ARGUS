# Phase 3 Evaluation Reconciliation (`dev_scenarios.json`)

## 1. Summary
- **Original Dataset (`data/evaluation/dev_scenarios.json`, preserved untouched):** `17/30` exact status matches, `10/30` false verifications, `30/30` valid citations.
- **Root Cause Breakdown (13 Unmatched Scenarios):**
  - `INVALID_OR_INCOMPLETE_TEST_FIXTURE`: **8** (`SCEN-DEV-03, 04, 05, 09, 10, 17, 24, 25`) — Phase 1 `dev_scenarios.json` only populated `asset_tag_hint` and `location_marker` without observed model/voltage/quantity/conflict attributes.
  - `REASONING_ENGINE_DEFECT`: **3** (`SCEN-DEV-09/25` missing `model_number` gate, `SCEN-DEV-14` per-document unapproved draft masking, `SCEN-DEV-18` `unresolved_prerequisites` not emitted as `UNRESOLVED_PREREQUISITE`).
  - `INCORRECT_EXPECTED_OUTCOME` / `CORRECT_ABSTENTION`: **3** (`SCEN-DEV-11, 15` unlisted asset abstaining as `NEEDS_MORE_EVIDENCE`; `SCEN-DEV-12` missing `DELIVERY_RECEIVING` intent).

## 2. Case-by-Case Reconciliation

| Scenario ID | Original Expected | Actual (Phase 3) | Classification | Root Cause & Correction |
|---|---|---|---|---|
| `SCEN-DEV-03` | `MISMATCH_DETECTED` | `VERIFIED_AGAINST_RECORDS` | `INVALID_OR_INCOMPLETE_TEST_FIXTURE` | No discordant `model_number` or `category` in `input_observations`. Added `model_number: SYNTH-WRONG-999` in `dev_scenarios_v2_corrected.json`. |
| `SCEN-DEV-04` | `MISMATCH_DETECTED` | `VERIFIED_AGAINST_RECORDS` | `INVALID_OR_INCOMPLETE_TEST_FIXTURE` | No discordant `voltage` in `input_observations`. Added `voltage: 208 V` in v2 fixture. |
| `SCEN-DEV-05` | `MISMATCH_DETECTED` | `VERIFIED_AGAINST_RECORDS` | `INVALID_OR_INCOMPLETE_TEST_FIXTURE` | No `quantity` attribute in `input_observations`. Added `quantity: 3` + `DELIVERY_RECEIVING` intent in v2 fixture. |
| `SCEN-DEV-09` | `NEEDS_MORE_EVIDENCE` | `VERIFIED_AGAINST_RECORDS` | `INVALID_OR_INCOMPLETE_TEST_FIXTURE` + `REASONING_ENGINE_DEFECT` | Engine allowed `VERIFIED_AGAINST_RECORDS` without observed `model_number`. Fixed `decision_engine.py` gate + removed clean `asset_tag` hint in v2 fixture. |
| `SCEN-DEV-10` | `HUMAN_REVIEW_REQUIRED` | `VERIFIED_AGAINST_RECORDS` | `INVALID_OR_INCOMPLETE_TEST_FIXTURE` | No conflicting/unknown `serial_number` in `input_observations`. Added `serial_number: SN-UNKNOWN-999` conflict in v2 fixture. |
| `SCEN-DEV-11` | `HUMAN_REVIEW_REQUIRED` | `NEEDS_MORE_EVIDENCE` | `CORRECT_ABSTENTION` | `APEX-UNLISTED-999` is unknown; abstaining with `NEEDS_MORE_EVIDENCE` and requesting nameplate/PO is appropriate. |
| `SCEN-DEV-12` | `HUMAN_REVIEW_REQUIRED` | `MISMATCH_DETECTED` | `INCORRECT_EXPECTED_OUTCOME` | `APEX-SERV-114` at `LOC-F1-RECV` under `INSTALLATION_CHECK` triggered `LOCATION_MISMATCH`; v2 fixture sets `DELIVERY_RECEIVING` intent + duplicate delivery conflict. |
| `SCEN-DEV-14` | `HUMAN_REVIEW_REQUIRED` | `VERIFIED_AGAINST_RECORDS` | `REASONING_ENGINE_DEFECT` | `DOC-MECH-004:Rev B` masked unapproved `DOC-ELEC-009:Rev C`. Fixed `document_authority.py` / `decision_engine.py` to flag documents with only unapproved drafts. |
| `SCEN-DEV-15` | `HUMAN_REVIEW_REQUIRED` | `NEEDS_MORE_EVIDENCE` | `CORRECT_ABSTENTION` | `APEX-XFER-999` does not exist in `PROJECT-APEX`; `NEEDS_MORE_EVIDENCE` abstention is correct. |
| `SCEN-DEV-17` | `HUMAN_REVIEW_REQUIRED` | `VERIFIED_AGAINST_RECORDS` | `INVALID_OR_INCOMPLETE_TEST_FIXTURE` | No conflicting `location_marker` in `input_observations`. Added `location_marker` conflict in v2 fixture. |
| `SCEN-DEV-18` | `MISMATCH_DETECTED` | `VERIFIED_AGAINST_RECORDS` | `REASONING_ENGINE_DEFECT` | `schedule_impact.py` found `unresolved_prerequisites`, but `decision_engine.py` did not emit `UNRESOLVED_PREREQUISITE` or block verification. Fixed in `decision_engine.py`. |
| `SCEN-DEV-24` | `MISMATCH_DETECTED` | `VERIFIED_AGAINST_RECORDS` | `INVALID_OR_INCOMPLETE_TEST_FIXTURE` | No adversarial text or discordant attribute in `input_observations`. Added untrusted injection text + wrong `model_number` in v2 fixture. |
| `SCEN-DEV-25` | `NEEDS_MORE_EVIDENCE` | `VERIFIED_AGAINST_RECORDS` | `INVALID_OR_INCOMPLETE_TEST_FIXTURE` + `REASONING_ENGINE_DEFECT` | Missing `model_number` & `location_marker` should trigger `NEEDS_MORE_EVIDENCE`; fixed `decision_engine.py` gate + v2 partial input. |
