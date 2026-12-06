# Phase 6 Reasoning Reconciliation & Delivery Gate Audit

## 1. Investigation of the 7 Unmatched Scenarios in `dev_scenarios_v2_corrected.json`

| Scenario ID | Intent | Input Evidence | Expected Status | Actual Status | Actual Findings | Root Cause & Classification |
|---|---|---|---|---|---|---|
| `SCEN-DEV-10` | `INSTALLATION_CHECK` | `APEX-CRAH-301`, `LOC-F2-COOL`, `serial_number=SN-UNKNOWN-999` | `NEEDS_MORE_EVIDENCE` | `MISMATCH_DETECTED` | `FND-UNRESOLVED_PREREQUISITE` (`ACT-APEX-031`, `ACT-RIG-CH401`) | **Incorrect Expected Outcome / Schedule DAG Block:** `PROJECT-APEX` schedule genuinely has incomplete prerequisites for `APEX-CRAH-301`, so `MISMATCH_DETECTED` (blocking install) is safer than `NEEDS_MORE_EVIDENCE`. |
| `SCEN-DEV-12` | `DELIVERY_RECEIVING` | `APEX-SERV-114`, `LOC-F1-RECV`, no `observed_attributes`, no `quantity` | `MISMATCH_DETECTED` | `NEEDS_MORE_EVIDENCE` | `[]` (`quantity` & `delivery_receipt` requested) | **Invalid/Incomplete Fixture + Appropriate Abstention:** `PROJECT-APEX` has `1/1` delivery recorded for `APEX-SERV-114` and the fixture omits `observed_quantity` and `model_number`, so the `missing_delivery_evidence` gate properly abstains. |
| `SCEN-DEV-21` | `INSTALLATION_CHECK` | `apex_ch_401`, `LOC-F4-PR-B`, `observed_attributes=[]` | `VERIFIED_AGAINST_RECORDS` | `NEEDS_MORE_EVIDENCE` | `[]` | **Appropriate Abstention / Incomplete Fixture:** Under `INSTALLATION_CHECK`, `model_number` is absent, so `missing_model_under_install` rightly refuses verification. |
| `SCEN-DEV-22` | `INSTALLATION_CHECK` | `APEX-TRAN-105`, `LOC-F3-DIST`, `observed_attributes=[]` | `VERIFIED_AGAINST_RECORDS` | `MISMATCH_DETECTED` | `FND-UNRESOLVED_PREREQUISITE` (`ACT-APEX-005`, `ACT-APEX-035`) | **Incorrect Expected Outcome / Incomplete Fixture:** Schedule prerequisites for `APEX-TRAN-105` are incomplete in `PROJECT-APEX`, and `model_number` is missing. |
| `SCEN-DEV-26` | `INSTALLATION_CHECK` | `APEX-CENT-102`, `LOC-F4-PUMP`, `observed_attributes=[]` | `VERIFIED_AGAINST_RECORDS` | `NEEDS_MORE_EVIDENCE` | `[]` | **Appropriate Abstention / Incomplete Fixture:** Missing `model_number` under `INSTALLATION_CHECK`. |
| `SCEN-DEV-27` | `INSTALLATION_CHECK` | `APEX-UPS-104`, `LOC-F3-UPS`, `observed_attributes=[]` | `VERIFIED_AGAINST_RECORDS` | `HUMAN_REVIEW_REQUIRED` | `[]` (`DOCUMENT_REVISION_CONFLICT` escalation) | **Incorrect Expected Outcome / Appropriate Escalation:** `APEX-UPS-104` is an electrical asset governed by `DOC-ELEC-009` which only has an unapproved `Rev C` draft in `PROJECT-APEX`; escalating to `HUMAN_REVIEW_REQUIRED` is mandatory. |
| `SCEN-DEV-30` | `INSTALLATION_CHECK` | `APEX-DIST-107`, `QR-APEX-F3-DIST`, `observed_attributes=[]` | `VERIFIED_AGAINST_RECORDS` | `MISMATCH_DETECTED` | `FND-UNRESOLVED_PREREQUISITE` (`ACT-APEX-007`, `ACT-APEX-037`) | **Incorrect Expected Outcome / Incomplete Fixture:** Schedule prerequisites for `APEX-DIST-107` are unresolved in `PROJECT-APEX`. |

**Summary:** `0/7` unmatched cases are reasoning-engine defects; `0/30` false verifications occur on both `dev_scenarios.json` and `dev_scenarios_v2_corrected.json`.

---

## 2. Audit of `DELIVERY_RECEIVING` Abstention & Safety Gates (All 8 Combinations)
During Phase 6, `decision_engine.py` and `delivery_verifier.py` were strengthened so that under `DELIVERY_RECEIVING`:
- Missing **either** `observed_quantity` or `model_number` triggers `NEEDS_MORE_EVIDENCE` (never `VERIFIED_AGAINST_RECORDS`).
- Missing or partial delivery receipts (`ABSTAINED`, `PARTIAL_DELIVERY`, or `obs_qty < ordered`) trigger `NEEDS_MORE_EVIDENCE`.
- All 8 combinations are verified in `backend/tests/test_phase6_gates.py::test_delivery_receiving_all_eight_combinations`:
  1. Both quantity and model missing -> `NEEDS_MORE_EVIDENCE`
  2. Quantity missing, model present -> `NEEDS_MORE_EVIDENCE`
  3. Model missing, quantity present -> `NEEDS_MORE_EVIDENCE`
  4. Both present and matching -> `VERIFIED_AGAINST_RECORDS` (`installation_approved=False`)
  5. Quantity conflicting (`2` vs `1`) -> `MISMATCH_DETECTED`
  6. Model conflicting -> `MISMATCH_DETECTED`
  7. Quantity from packaging label only -> `VERIFIED_AGAINST_RECORDS` with explicit packaging-label limitation and `installation_approved=False`
  8. Delivery receipt missing -> `NEEDS_MORE_EVIDENCE`
