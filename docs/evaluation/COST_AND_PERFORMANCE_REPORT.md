# Cost & Performance Benchmark Report (Phase 6)

## 1. Official Gemini API Pricing Basis
- **Runtime Model:** `gemini-2.5-flash`
- **Standard Paid-Tier Reference Rates (Google Gemini API):**
  - Input (Text / Image / Video): **\$0.30 / 1M tokens**
  - Output (Text & Thinking): **\$2.50 / 1M tokens**
- Updated `backend/argus/providers/gemini_provider.py` `_ESTIMATED_RATES_PER_1M["gemini-2.5-flash"]` to `(0.30, 2.50)`.
- **Local Mode (`Config C`):** Tesseract `5.5.0` + OpenCV QR + deterministic neuro-symbolic reasoning = **\$0.00 API cost**.

## 2. Measured Latency & Cost (`phase6_benchmark_results.json`)
- **Deterministic Contextual Reasoning (`n=82` across Partitions A, B, C):**
  - Partition A (`n=30`): mean `1.047 ms`, median `0.991 ms`, p95 `1.949 ms`, max `2.163 ms`.
  - Partition B (`n=30`): mean `2.324 ms`, median `0.951 ms`, p95 `1.421 ms`, max `44.169 ms`.
  - Partition C (`n=22`): mean `0.712 ms`, median `0.695 ms`, p95 `0.754 ms`, max `0.847 ms`.
- **End-to-End Local ARGUS (`Config C`, `n=6` real images):**
  - `176.88 ms – 480.91 ms` per image (`$0.00` model cost).
- **Full Hybrid ARGUS (`Config D`, `n=6` real images, 4 live Gemini calls + 2 graceful 503 fallbacks):**
  - `3.54 s – 16.19 s` per image; `5,860` input tokens across 4 live calls (~`1,465` tokens/call -> ~`\$0.00044` input cost per call at `\$0.30/1M`, well below the `\$0.01/inspection` target).
- **Gemini-only (`Config A`, `n=6`):**
  - `25,181` input / `531` output tokens across 4 succeeded calls (`2` failed with `503 UNAVAILABLE`).
