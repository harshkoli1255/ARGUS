# Agent Workflow — Bounded Inspection State Machine

## 1. State Machine Overview

```
[RECEIVED] -> [VALIDATED] -> [QUALITY_CHECKED] -> [OBSERVATIONS_EXTRACTED]
                                                            |
                                                            v
[CONFLICT_REVISION_CHECK] <- [CONTEXT_RETRIEVED] <- [IDENTITY_RESOLVED]
          |
          v
[DETERMINISTIC_VERIFICATION]
          |
          +--> (Insufficient / Ambiguous) --> [NEEDS_MORE_EVIDENCE] (Persisted)
          |                                           |
          |                          (User provides additional evidence)
          |                                           v
          |                                 [RESUMED -> OBSERVATIONS_EXTRACTED]
          |
          +--> (Contradiction / High Risk) -> [HUMAN_REVIEW_REQUIRED]
          |
          +--> (Discrepancy Found) ---------> [MISMATCH_DETECTED]
          |
          +--> (All Checks Pass) -----------> [VERIFIED_AGAINST_RECORDS]
```

## 2. State Transition Rules
1. **Validation & Sanitization:** Reject malformed payloads; strip EXIF/PII metadata from images; wrap untrusted document text with prompt-injection boundaries.
2. **Evidence Quality Assessment:** Check readability/resolution/completeness before expensive reasoning.
3. **Bounded Tool Execution:** Maximum step budget (e.g., `max_steps = 8`) and bounded model retries (`max_retries = 2`, `timeout = 30s`) prevent infinite loops.
4. **Pause & Resume:** When `NEEDS_MORE_EVIDENCE` is reached, state is persisted to SQLite (`inspections` + `audit_events`) along with explicit `EvidenceRequest` objects. Calling `provide_additional_evidence` resumes the exact `inspection_id`.
5. **Citation Gate:** Before returning `VERIFIED_AGAINST_RECORDS` or `MISMATCH_DETECTED`, every `InspectionFinding` must reference at least one valid, resolvable `EvidenceReference`.
6. **Safety & Abstention Rule:** `VERIFIED_AGAINST_RECORDS` never implies structural, electrical, or life-safety approval. Consequential actions always set `human_review_required = True`.

## 3. Planned Phase 1 Implementation
In Phase 0, the state enums, `InspectionResult` / `AuditEvent` schemas, and SQLite persistence tables are established. The full execution engine (`backend/argus/workflows/`) will be implemented in Phase 1.
