# Final Claims Audit — ARGUS (`v1.0.0-rc.1`)

| Claim | Status | Exact Source & Scope |
|---|---|---|
| `15/15` Phase 7.2 live scenarios (`240–456 ms`) | **Verified** | `phase7_2_live_intelligence.json` (local OCR/QR mode) |
| `22/22` corrected diagnostic (`0/14` false verifs, `16/16` cites) | **Verified (Diagnostic)** | `phase6_1_benchmark_results.json` (`eval_scenarios_v2_corrected.json`) |
| `6/6` dev generalization (`0/2` false verifs) | **Verified (Dev-Authored)** | `phase6_1_benchmark_results.json` (`generalization_regression_v6_1.json`) |
| Historical baselines preserved (`18/30` A, `23/30` B, `4/22` C) | **Verified** | `phase6_1_benchmark_results.json` (C had unwired `APEX-SPLIT-*` tags) |
| `39/39` backend/MCP tests, `20` MCP tools, `152/152` SHA-256 checks | **Verified** | `pytest`, `make mcp-demo`, `TRUST_AND_EVIDENCE_AUDIT.md` |
| Independent blind holdout | **Pending** | `scripts/score_holdout.py` ready; awaiting team inputs |
| Direct Kaya Amber integration | **Awaiting Access** | Standard `stdio` MCP verified; proprietary Amber access pending |
| `100%` real-world accuracy / prevented losses / engineering approval | **Rejected / Never Claimed** | `installation_approved=false` always; synthetic data only |
