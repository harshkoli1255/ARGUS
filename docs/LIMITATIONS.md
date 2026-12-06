# Known Limitations — ARGUS

1. **Synthetic Data:** `PROJECT-APEX` and `PROJECT-MERIDIAN` are synthetic construction fixtures (`32` assets), not a deployed real construction-site pilot.
2. **Independent Holdout Pending:** Blind team-authored holdout evaluation (`scripts/score_holdout.py`) is ready and awaiting external team inputs; `22/22` `C2` and `6/6` `Gen-Reg` are diagnostic/developer-authored results.
3. **Kaya Amber Integration Status:** Standard 20-tool `stdio` MCP server is implemented and tested, but direct integration with the proprietary Kaya Amber environment is **awaiting authorized organizer access**.
4. **Upstream Model Availability:** `gemini-2.5-flash` experienced intermittent `503 UNAVAILABLE` responses during Phase 6 benchmarking (handled via bounded fallback to local Tesseract + OpenCV QR).
5. **Small Comparative Sample:** The 4-configuration comparative image benchmark covers `6` representative image cases (`CMP-01..CMP-06`).
6. **Authentication:** Single-workspace local-first demo without multi-tenant authentication.
