# Inspection Decision Policy & Trust Gates

## Status Precedence
1. `HUMAN_REVIEW_REQUIRED`: Triggered by `CONFLICTING_IDENTIFIERS`, spatial `CONFLICT`, or unresolved `DOCUMENT_REVISION_CONFLICT`.
2. `MISMATCH_DETECTED`: Triggered by confirmed critical/spec/location/delivery mismatches (preserved even if other optional attributes are missing).
3. `NEEDS_MORE_EVIDENCE`: Triggered when asset identity is unresolved/ambiguous, location is `UNKNOWN`/`STALE`, or required spec/units are missing/incomparable.
4. `VERIFIED_AGAINST_RECORDS`: All required checks for the selected `InspectionIntent` satisfied. **Never implies engineering or safety clearance (`installation_approved=False`).**
