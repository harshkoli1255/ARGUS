# Controlled Comparative Evaluation Report (Phase 6)

**Protocol:** `argus-eval-v6.0` | **Artifact:** `data/evaluation/artifacts/phase6_benchmark_results.json` | **Date:** `2026-12-04`

## 1. Partition Benchmark Summary (Deterministic Contextual Reasoning)
| Partition | Dataset | `n` | Exact Match | False Verifications (Rate among Non-Verified) | Appropriate Abstention | Valid Citations | Median / P95 Latency |
|---|---|---|---|---|---|---|---|
| **A. Original Dev** | `dev_scenarios.json` | 30 | `18/30` (`60.0%`) | **`0/30`** (`0/23 = 0.0%`) | `11/13` (`84.62%`) | `30/30` | `0.991 ms` / `1.949 ms` |
| **B. Corrected Dev** | `dev_scenarios_v2_corrected.json` | 30 | `23/30` (`76.67%`) | **`0/30`** (`0/23 = 0.0%`) | `11/12` (`91.67%`) | `30/30` | `0.951 ms` / `1.421 ms` |
| **C. Eval Partition** | `eval_scenarios.json` | 22 | `4/22` (`18.18%`) | **`0/22`** (`0/17 = 0.0%`) | `4/4` (`100.0%`) | `22/22` | `0.695 ms` / `0.754 ms` |

> **Why `eval_scenarios.json` is `4/22` exact match with `0/22` false verifications:** Many `eval_scenarios.json` entries omit `observed_attributes` in the stub fixture (`obs_27.png`, etc.), so ARGUS's mandatory `missing_model_under_install` and `UNRESOLVED_PREREQUISITE` gates conservatively abstain (`NEEDS_MORE_EVIDENCE`) or block (`MISMATCH_DETECTED`) rather than guessing `VERIFIED_AGAINST_RECORDS`.

---

## 2. Controlled Comparative Benchmark (`n=6` Identical Image Cases)
All four configurations ran on the exact same 6 `PROJECT-APEX` observation images (`CMP-01` through `CMP-06`), with `gemini-2.5-flash` (`max_gemini_calls=18`):

| Configuration | Errors (503/Timeout) | False Verifications on `CMP-01..06` | Blurred `CMP-06` (`obs_27_blurred.png`) | Observed Tokens | Est. Paid-Tier Cost (USD) | Latency Range |
|---|---|---|---|---|---|---|
| **A. Gemini-only** | `2/6` (`503 UNAVAILABLE`) | **`2` (`CMP-05`, `CMP-06` falsely `VERIFIED_AGAINST_RECORDS`)** | **Failed** (`VERIFIED_AGAINST_RECORDS`) | `25,181` in / `531` out | `\$0.004096` | `1.93 s – 15.44 s` |
| **B. Gemini + Retrieval** | `3/6` (`503 UNAVAILABLE`) | `0/3` completed (`3` errored) | `MISMATCH_DETECTED` | `9,057` in / `443` out | `\$0.001624` | `3.70 s – 7.22 s` |
| **C. Local Deterministic ARGUS** | **`0/6`** | **`0/6`** | **`NEEDS_MORE_EVIDENCE` (Correct Abstention)** | `0` | `\$0.000000` | `0.18 s – 0.48 s` |
| **D. Full ARGUS (Hybrid + Agent)** | **`0/6`** (graceful fallback on 503) | **`0/6`** | **`NEEDS_MORE_EVIDENCE` (Correct Abstention)** | `5,860` total (4 live Gemini calls) | `~ \$0.0009` (approx. input rate) | `3.54 s – 16.19 s` |

### Key Takeaways
1. **Safety:** Raw Gemini-only (`Config A`) falsely verified a blurred, unreadable nameplate (`CMP-06`), whereas both `Config C` and `Config D` abstained safely (`NEEDS_MORE_EVIDENCE`).
2. **Resilience:** When `gemini-2.5-flash` returned `503 UNAVAILABLE` under upstream load (`2/6` in Config A, `3/6` in Config B), `Config D (Full ARGUS)` suffered **`0/6` workflow failures** by automatically falling back to local Tesseract OCR + OpenCV QR + deterministic neuro-symbolic reasoning.
