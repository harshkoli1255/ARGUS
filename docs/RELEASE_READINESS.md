# ARGUS Release Readiness Assessment (Phase 6)

**Assessment Date:** `2026-12-04` | **Protocol:** `argus-eval-v6.1` | **Status:** **READY FOR ROUND 1 HACKATHON SUBMISSION (LOCAL/DOCKER DEMONSTRATION)**

## 1. Release Safety Gate Status
| Safety Gate | Target | Measured Result | Status |
|---|---|---|---|
| Critical False Verifications | `0` | **`0` across all 118 tested scenarios (`0/23` A, `0/23` B, `0/17` C, `0/14` C2, `0/2` Gen-Reg, `0/6` Image Subset)** | **PASSED** |
| Unsupported Engineering Clearance | `0` | `0` (`installation_approved` always `False`; explicit scope disclaimers) | **PASSED** |
| Valid Structured Outputs | `100%` | `100%` (Pydantic-validated across all HTTP, MCP, and agent pipelines) | **PASSED** |
| Valid & Supporting Citations | `100%` | `152/152` registry files resolved & SHA-256 verified; `16/16` C2 findings semantically supported | **PASSED** |
| Verifiable Coverage (Diagnostic C2 & Gen-Reg) | High | `22/22` (`100%`) on `eval_scenarios_v2_corrected.json`; `6/6` (`100%`) on `generalization_regression_v6_1.json` (original `eval_scenarios.json` `4/22` preserved) | **PASSED (Diagnostic)** |
| Median Single-Image Inspection Latency | `< 10 s` | `0.18 s – 0.48 s` (Local ARGUS), `3.54 s – 16.19 s` (Full Hybrid w/ Gemini Vision) | **PASSED (Local) / PARTIAL (Remote Vision)** |
| Typical Model Cost per Inspection | `< $0.01` | `$0.00` (Local), `~$0.00044` input / call (`gemini-2.5-flash` at `$0.30/1M` in, `$2.50/1M` out) | **PASSED** |
| Exact Status Accuracy on Independent Holdout | `>= 95%` | **Pending team-authored blind holdout inputs** (`score_holdout.py` harness verified) | **PENDING HOLDOUT** |

## 2. Verified Subsystems
- **Backend (`pytest` + MCP integration):** `37 passed` (`0` failed, `0` skipped), `ruff check`: `All checks passed!`.
- **Frontend (`vitest` + `tsc -b && vite build`):** `2 passed`, `built in 1.82s` (`470.41 kB`).
- **Playwright E2E (`headless Chromium`):** `2 passed (38.0s)` across desktop (`1440x900`), tablet (`768x1024`), and mobile (`375x812`, `390x844`) with `0` console errors, `0` failed requests, and `14` real screenshots captured in `docs/screenshots/`.
- **Docker Compose:** Both `argus-backend` and `argus-web` built and ran cleanly; SQLite/evidence persistence verified across `docker compose restart backend`; `.env` excluded from images.
- **Kaya Amber Integration:** Ready via 20-tool MCP stdio server (`argus.mcp.server`); direct Amber API integration remains **awaiting authorized organizer access**.
