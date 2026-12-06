# Runtime Model & Cost Card — ARGUS

## 1. Runtime Components
- **Multimodal Vision (Optional Hybrid):** Google `gemini-2.5-flash` via official `google-genai` SDK (`temperature=0.0`).
- **Local Perception:** `Tesseract 5.5.0` (`pytesseract`) OCR + `OpenCV` QR marker decoder.
- **Contextual Reasoning & Agent:** Deterministic neuro-symbolic rules (`decision_engine.py`, `NetworkX` graph, `RapidFuzz`), SQLite WAL persistence.
- *(Development tools such as coding assistants, Vitest, Ruff, and Playwright are build/test tools, not runtime dependencies.)*

## 2. Token Usage & Estimated Paid-Tier Cost
- **Official `gemini-2.5-flash` Standard Paid-Tier Reference Rates:** **`\$0.30 / 1M` input tokens**, **`\$2.50 / 1M` output tokens** (incl. thinking tokens where billed).
- **Local Mode (`Config C`):** `\$0.00` external API fee per inspection (compute/hosting infrastructure costs still apply in deployment).
- **Full Hybrid ARGUS (`Config D`, `n=6` comparative run):** `5,860` input tokens across 4 live Gemini calls (`~1,465` tokens/call ≈ **`\$0.00044` input cost per call**; well under `\$0.01/inspection`), plus `2` graceful local fallbacks (`\$0.00` API cost).
- **Gemini-only Baseline (`Config A`, `n=6`):** `25,181` input + `531` output tokens across 4 succeeded calls (`\$0.00888` equivalent paid-tier cost).
- **Retries & Resumption:** Retries are bounded (`ExecutionBudget`); supplemental evidence submission incurs at most 1 additional perception pass per resume cycle.
