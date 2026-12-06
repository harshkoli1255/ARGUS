# Frozen Evaluation Protocol & Benchmark Methodology (Phase 6)

- **Protocol Version:** `argus-eval-v6.0`
- **Freeze Timestamp:** `2026-12-04T19:56:00+05:30`
- **Source Fingerprint (`backend/argus/**/*.py` SHA-256):** `97f0f38e8b3257e6d41481f4488523fbaa134ff68eeb72d257fea6c614a9fcd0`
- **Execution Environment:** macOS (darwin), Python `3.12.16` (`backend/.venv`), Tesseract `5.5.0`, OpenCV QR decoder, SQLite WAL persistence.
- **Runtime Model Identifier (when authorized):** `gemini-2.5-flash` (`temperature=0.0`, `max_output_tokens=2048`, prompt version `argus-perception-v2` / `argus-baseline-v6`).
- **Reasoning Policy Version:** `decision_engine-p6-v1` (RapidFuzz entity threshold `>= 85`, numeric spec tolerance `±2%` default or `±10%` where specified, mandatory `missing_model_under_install` and `missing_delivery_evidence` abstention gates).

## 1. Frozen Dataset Partitions & SHA-256 Hashes
| Partition | Path | SHA-256 | Role |
|---|---|---|---|
| **A. Original Dev** | `data/evaluation/dev_scenarios.json` | `1d82009f5c8a6ff8626738f94db5d31348356bd81a4d17c0b742e00c289272d9` | Historical baseline (`n=30`, preserved untouched) |
| **B. Corrected Dev** | `data/evaluation/dev_scenarios_v2_corrected.json` | `c4f899ec9903895d1294400f6e1c252e5c69605a99053336bd486aa536bb4cc0` | Corrected development diagnostics (`n=30`) |
| **C. Eval Partition** | `data/evaluation/eval_scenarios.json` | `2f62d6763cb696448f2231ea7361c1b7c7d7e6b9c0a179c712488734840c6dba` | Synthetic evaluation partition (`n=22`) |
| **D. Team Holdout** | External input-only manifest | *Pending team submission* | Independently authored holdout (not agent-generated) |
| **E. Smartphone Evidence** | External physical photos | *Pending capture* | Real smartphone photos of printed QR/nameplate mockups |

## 2. Inspection Status Semantics
- `VERIFIED_AGAINST_RECORDS`: Observed attributes and location match authoritative project records for the selected intent (`installation_approved` remains `False`).
- `MISMATCH_DETECTED`: Confirmed discrepancy in specification, model, category, location, delivery quantity, or unresolved schedule prerequisites.
- `NEEDS_MORE_EVIDENCE`: Appropriate abstention when critical evidence is missing, unreadable, or incomparable.
- `HUMAN_REVIEW_REQUIRED`: Escalation for conflicting identifiers, conflicting location markers, or unapproved governing document revisions.

## 3. Inclusion, Exclusion & Fairness Rules
- All comparative configurations (A: Gemini-only, B: Gemini + Document Retrieval, C: Local Deterministic ARGUS, D: Full ARGUS) run on the identical eligible sample set with identical ground-truth labels and no leakage of expected outcomes.
- No difficult cases are dropped from denominators; any API quota/budget subset is explicitly disclosed.
