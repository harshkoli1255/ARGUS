# Claims Verification — ARGUS Pitch Deck

| Metric / Claim in Deck | Exact Slide | Verified Source Artifact | Scope / Limitation |
|---|---|---|---|
| `15/15` Phase 7.2 live scenarios (`240–456 ms`) | Slide 08 | `data/evaluation/artifacts/phase7_2_live_intelligence.json` | Local OCR/QR + deterministic mode (`GEMINI_API_KEY=""`) |
| `22/22` corrected diagnostic (`0/14` false verifs, `16/16` cites) | Slide 08 | `data/evaluation/artifacts/phase6_1_benchmark_results.json` | Diagnostic `eval_scenarios_v2_corrected.json` (not blind holdout) |
| `6/6` dev generalization (`0/2` false verifs, `0.158 ms` reasoning) | Slide 08 | `data/evaluation/artifacts/phase6_1_benchmark_results.json` | `generalization_regression_v6_1.json` (reasoning latency only) |
| `39/39` backend & MCP pytest, `20` MCP tools, `2/2` Playwright E2E | Slide 08 | `PHASE_7_2_IMPLEMENTATION_REPORT.md` | Verified against live Docker stack |
| `152/152` evidence registry SHA-256 checks | Slide 06, 08 | `docs/evaluation/TRUST_AND_EVIDENCE_AUDIT.md` | Synthetic `PROJECT-APEX` & `PROJECT-MERIDIAN` |
| Gemini-only `2/6` `503` & `2/6` false verifs vs ARGUS `0/6` | Slide 05 | `data/evaluation/artifacts/phase6_benchmark_results.json` | Controlled `n=6` image comparison (`CMP-01..06`) |
| `gemini-2.5-flash` (`$0.30/1M` in, `$2.50/1M` out; `~$0.00044`/call) | Slide 08 | `docs/MODEL_AND_COST_CARD.md` | Estimated paid-tier ref from `Config D` input tokens |
| Original Partition C `4/22` disclosed | Slide 08 | `docs/evaluation/PARTITION_C_RECONCILIATION.md` | Nonexistent `APEX-SPLIT-*` tags & zero attrs |
| Independent Holdout & Direct Amber Integration | Slide 08, 09, 10 | `docs/LIMITATIONS.md`, `docs/SUBMISSION_CHECKLIST.md` | Explicitly marked **Pending** / **Awaiting Authorized Access** |
