# Phase 6.1 Evaluation Report — Generalization & Stabilization

**Protocol:** `argus-eval-v6.1` | **Artifact:** `data/evaluation/artifacts/phase6_1_benchmark_results.json` | **Date:** `2026-12-04`

## 1. Historical vs. Post-Fix Partition Summary
| Partition | Dataset | `n` | Exact Match | False Verifications (Non-Verif Denom.) | Verifiable Coverage | Appropriate Abstention | Excessive Abstention | Median / P95 Latency |
|---|---|---|---|---|---|---|---|---|
| **A. Original Dev (Unchanged)** | `dev_scenarios.json` | 30 | `18/30` (`60.0%`) | **`0/23`** (`0.0%`) | `0/7` | `11/13` | `4` | `0.892 ms` / `1.388 ms` |
| **B. Corrected Dev (Unchanged)** | `dev_scenarios_v2_corrected.json` | 30 | `23/30` (`76.7%`) | **`0/23`** (`0.0%`) | `2/7` | `11/12` | `2` | `0.894 ms` / `1.114 ms` |
| **C. Original Eval (Preserved)** | `eval_scenarios.json` | 22 | `4/22` (`18.2%`) | **`0/17`** (`0.0%`) | `0/5` | `4/4` | `5` (all `NO_MATCH` tags) | `0.683 ms` / `0.819 ms` |
| **C2. Corrected Eval (Diagnostic)** | `eval_scenarios_v2_corrected.json` | 22 | **`22/22` (`100.0%`)** | **`0/14`** (`0.0%`) | **`8/8`** | **`8/8`** | **`0`** | `0.919 ms` / `0.969 ms` |
| **G. Generalization Regression (Dev-Authored)** | `generalization_regression_v6_1.json` | 6 | **`6/6` (`100.0%`)** | **`0/2`** (`0.0%`) | **`4/4`** | `0/0` | **`0`** | `0.158 ms` / `0.178 ms` |

## 2. Controlled Comparative Breakdown (`n=6`, Separating Availability vs. Accuracy vs. Fallback)
Preserved from `phase6_benchmark_results.json` (`gemini-2.5-flash` paid-tier ref: `\$0.30/1M` in, `\$2.50/1M` out):
- **Config A (Gemini-only):** `6` attempted, `4` completed (`2` `503 UNAVAILABLE` provider failures), `2/6` false verifications (`CMP-05`, `CMP-06` blurred), `25,181` in / `531` out tokens (`\$0.00888` at updated rates).
- **Config B (Gemini + Retrieval):** `6` attempted, `3` completed (`3` `503 UNAVAILABLE`), `0/3` completed false verifications, `9,057` in / `443` out tokens (`\$0.00382` at updated rates).
- **Config C (Local Deterministic ARGUS):** `6/6` completed (`0` failures), **`0/6` false verifications**, `0` tokens (`\$0.00`), `176.88 ms – 480.91 ms`.
- **Config D (Full Hybrid ARGUS + Agent):** `6/6` completed (`4` live Gemini hybrid + `2` graceful local fallback after `503`), **`0/6` false verifications**, `5,860` tokens, `3.54 s – 16.19 s`.

## 3. Semantic Evidence Support Audit
- `16/16` findings emitted across `eval_scenarios_v2_corrected.json` carried non-empty `EvidenceReference` records with valid excerpts and identifiers (`0` fabricated sources).
