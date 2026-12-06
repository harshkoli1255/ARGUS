# Reasoning Engine Architecture — ARGUS Phase 3

## Neuro-Symbolic Separation
- **Perception (AI + CV/OCR):** Extracts unstructured visual attributes into `PerceptionResult` without seeing expected database records.
- **Reasoning (`backend/argus/reasoning/`):** Pure deterministic Python + RapidFuzz + NetworkX performs entity resolution, document authority resolution, Decimal-safe specification checks, intent-aware spatial verification, temporal timeline checks, delivery reconciliation, schedule DAG impact, and counterfactual simulation.
- **Authoritative Output:** `InspectionResult` with `installation_approved=False` and `human_review_required=True`.
