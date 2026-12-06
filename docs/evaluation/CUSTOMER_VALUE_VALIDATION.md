# Customer Value Validation (Phase 6)

## 1. End-to-End Workflow Demonstrated
`Observe equipment (photo/QR/note) -> Retrieve focused project context -> Identify discrepancy -> Cite grounded evidence -> Explain downstream schedule exposure -> Recommend intervention`

## 2. Measured ARGUS Processing Times
- **Local Deterministic Pipeline (`Config C`, `n=6` images):** `176.88 ms – 480.91 ms` end-to-end (Tesseract OCR + OpenCV QR + Evidence Graph + Spec/Location/Delivery/Schedule verification).
- **Full Hybrid Agent Pipeline (`Config D`, `n=6` images):** `3.54 s – 16.19 s` end-to-end (multimodal perception + evidence fusion + adaptive state machine + grounded resolution planning).
- **Deterministic Reasoning Engine alone (`n=82` scenarios):** median `< 1.0 ms` (`0.695 ms – 0.991 ms`).

## 3. Scope Disclosure
- No external customer field study or fabricated manual timing comparison was conducted. Only directly measured ARGUS execution timings and verified discrepancy/abstention counts are reported here.
