# Evaluation Protocol & Split Methodology

## 1. Partitioning & Anti-Leakage Rules
- `data/evaluation/dev_scenarios.json`: 30 development scenarios covering all 25 required discrepancy, ambiguity, revision, schedule, and adversarial categories.
- `data/evaluation/eval_scenarios.json`: 22 synthetic evaluation-split scenarios using separate asset/observation indices.
- `data/evaluation/holdout_template.json`: Template for a teammate to create genuinely unseen holdout scenarios independently (with real smartphone photos of printed QR/equipment mockups) without exposing ground-truth labels to the implementation agent.
- **Runtime Isolation:** `LocalProjectContextProvider` and runtime APIs never read `data/evaluation/`.

## 2. Planned Phase 2 Baselines (Not Yet Executed)
1. Baseline A: LLM-only verification
2. Baseline B: LLM + contextual document retrieval
3. Baseline C: Full ARGUS neuro-symbolic + evidence-graph architecture

No benchmark accuracy numbers are reported in Phase 1 because the Phase 2 verification engine has not yet been executed.
