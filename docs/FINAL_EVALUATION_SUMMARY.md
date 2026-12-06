# Final Evaluation Summary — ARGUS (`argus-eval-v6.1`)

## 1. Partition Results (Deterministic Reasoning Engine Latency vs. End-to-End Latency)
> **Latency Distinction:** `0.158 ms – 0.919 ms` is **deterministic contextual reasoning latency only**. Full image-to-decision latency (including OCR/QR or Gemini Vision + SQLite persistence) is **`176.88 ms – 480.91 ms` (Local)** and **`3.54 s – 16.19 s` (Full Hybrid w/ Gemini)**.

| Partition | Dataset & Version | `n` | Exact Match | False Verifications (Non-Verif Denom.) | Abstention / Coverage | Median Reasoning Latency | Limitations |
|---|---|---|---|---|---|---|---|
| **A. Original Dev** | `dev_scenarios.json` (`v1`) | 30 | `18/30` (`60.0%`) | `0/23` (`0.0%`) | `11/13` abstain | `0.892 ms` | Early Phase 1 fixtures omit attributes on some mismatch/verified cases |
| **B. Corrected Dev** | `dev_scenarios_v2_corrected.json` (`v2`) | 30 | `23/30` (`76.7%`) | `0/23` (`0.0%`) | `11/12` abstain | `0.894 ms` | 7 remaining mismatches are conservative abstentions or schedule/doc blocks |
| **C. Original Eval (Preserved)** | `eval_scenarios.json` (`v1`) | 22 | `4/22` (`18.2%`) | `0/17` (`0.0%`) | `4/4` abstain | `0.683 ms` | Used non-existent `APEX-SPLIT-*` tags & zero `observed_attributes` |
| **C2. Corrected Eval (Diagnostic)** | `eval_scenarios_v2_corrected.json` (`v2`) | 22 | `22/22` (`100.0%`) | `0/14` (`0.0%`) | `8/8` verifiable · `8/8` abstain | `0.919 ms` | Diagnostic partition authored with real `PROJECT-APEX` records (not blind holdout) |
| **G. Generalization Regression** | `generalization_regression_v6_1.json` | 6 | `6/6` (`100.0%`) | `0/2` (`0.0%`) | `4/4` verifiable | `0.158 ms` | Developer-authored across `PROJECT-MERIDIAN` intents |
| **D. Independent Holdout** | `score_holdout.py` | — | **Pending** | **Pending** | **Pending** | — | Harness verified (`HOLD-001`); awaiting blind team-authored inputs |

## 2. Controlled Comparative Image Benchmark (`n=6`, Preserved from Phase 6)
| Configuration | Attempted / Completed | Provider 503 Errors | False Verifications | Tokens (In / Out) | Latency Range |
|---|---|---|---|---|---|
| **A. Gemini-only (`gemini-2.5-flash`)** | `6` / `4` | `2` | **`2`** (`CMP-05`, `CMP-06` blurred) | `25,181` / `531` | `1.93 s – 15.44 s` |
| **B. Gemini + Focused Retrieval** | `6` / `3` | `3` | `0/3` completed | `9,057` / `443` | `3.70 s – 7.22 s` |
| **C. Local Deterministic ARGUS** | `6` / `6` | `0` | **`0/6`** | `0` / `0` | `0.18 s – 0.48 s` |
| **D. Full Hybrid ARGUS + Agent** | `6` / `6` (`4` hybrid + `2` fallback) | `0` workflow failures | **`0/6`** | `5,860` total | `3.54 s – 16.19 s` |
