# ARGUS — Final Pre-Submission Functionality and Regression Test Report

**Date:** 2026-12-06  
**Release Candidate:** `v1.0.0-rc.1`  
**Hackathon:** Kaya AI Grand Challenge 2026 · Track 02: Contextual Intelligence (Student Division)  
**Target Submission:** December 6, 2026, 11:00 PM IST  

---

## 1. Executive Summary & Recommendation

**Recommendation: `GO` — Ready for submission preparation.**

All technical P0 and P1 quality gates passed against the live Dockerized application (`http://localhost:3000` and `http://localhost:8000`) after fixing a P1 collapsed-sidebar logo clipping defect (`AppShell.tsx`). Live `gemini-2.5-flash` image inference, local Tesseract OCR + OpenCV QR fallback, adaptive investigation resumption (`v1 → v2`), interactive Concept C Site Intelligence, 20-tool `stdio` MCP integration, dataset integrity (`49` files, `0` errors), and all automated test suites (`39` pytest, `2` Vitest, `3` Playwright E2E) passed with `0` failures. The only remaining items before final Devpost submission are user-owned materials (human voiceover recording, team/college/URL placeholders, GitHub push, and Devpost upload).

---

## 2. Concise Component Summary Table

| Component | Test Performed | Expected Result | Actual Result | Pass / Fail | Remaining Blocker |
|---|---|---|---|---|---|
| **Docker Stack & `/ready`** | `docker compose ps` & `GET /ready` | Both containers up, DB connected, 2 projects, 20 MCP tools, Gemini configured | `argus-backend-1` (`:8000`) & `argus-web-1` (`:3000`) Up; `projects_loaded=2`, `configured=true`, 20 tools | **PASS** | None |
| **Live Gemini Image Inference** | Real `POST /observations` + `agent-runs` across Cases A–I, L | `gemini-2.5-flash` extracts attributes, corroborates OCR, returns latency/tokens/cost | `available:gemini-2.5-flash`, `1110–4833 ms`, `1257–1298` in / `190–465` out tokens, `$0.00086–$0.00155` | **PASS** | None |
| **Local Fallback** | `make demo` & `pytest` local deterministic pipeline | Local Tesseract OCR + OpenCV QR work with `$0.00` API cost | `make demo` exited `0` (`MISMATCH_DETECTED` + `RUN-A57ADC9D2A` `v1 → v2`) | **PASS** | None |
| **AI Intelligence Matrix (A–L)** | 12 live investigations via real image bytes | Accurate verdicts, grounded citations, abstention on blurred/unknown, `installation_approved=false` | 12/12 grounded, `0` false verifications, `installation_approved=false` on all 12 | **PASS** | None (Case F nuance noted in §3) |
| **Collapsed Sidebar (P1 Fix)** | Playwright bounding-box & reload persistence check + visual inspection | Logo unclipped, expand button non-overlapping, state persisted in `localStorage` | Fixed in `AppShell.tsx`, rebuilt `argus-web-1`, verified in `sidebar-collapsed-fixed.png` | **PASS** | None |
| **Browser UI & All 14 Routes** | Playwright across desktop (`1440×900`), mobile (`390×844`), 8 responsive widths (`320–1920px`) | 0 console/HTTP errors, 0 overflow, working drawers/modals/themes | `3/3` Playwright E2E passed + custom QA check passed across all 14 routes | **PASS** | None |
| **Site Intelligence** | All 4 APEX floors, 2 MERIDIAN floors, zone sync, discrepancies, View Source Plan | Interactive pastel zones, `naturalWidth > 0` on source SVG modal, Light/Dark sync | Verified across all floors, projects, themes, and `320–1920px` viewports | **PASS** | None |
| **MCP Integration** | `make mcp-demo` + `tests/integration/test_mcp_integration.py` | 20 tools discovered & invoked via `stdio` with citations | 20 tools discovered, `gemini-2.5-flash` `200 OK`, `OBS-BA5D04C3B6` returned | **PASS** | Direct Amber API access awaiting organizer auth |
| **Dataset & Security Audit** | `validate_dataset.py` + secret grep + `.gitignore` audit | `0` dataset errors, `0` leaked secrets, `.env`/DBs/backups excluded | `PROJECT-APEX` & `PROJECT-MERIDIAN` valid (`0` errors, `49` files); `SECRET_SCAN_CLEAN` | **PASS** | None |
| **Submission Video** | `ffprobe` on `ARGUS_DEMO_ROUGH_CUT.mp4` + `manual-assets/` check | `< 5 min` 16:9 genuine Concept C footage + narration check | `219.32s` (`3m 39.32s`), `1280×720` H.264, `0` audio streams (silent rough cut) | **PASS (Rough Cut)** | Human `voiceover.m4a` recording pending |
| **Pitch Deck & Devpost** | Inspect PPTX (10 slides + notes), PDF (10 pages), thumbnails, Devpost markdown | Concept C assets, accurate claims, placeholders identified | All Concept C assets verified; Slide 10 & `README.md` placeholders identified | **PASS (Draft)** | Team name, members, college, GitHub/video URLs |

---

## 3. AI Intelligence Verification Matrix (Cases A–L, Live Docker Backend)

All 12 cases executed against `http://127.0.0.1:8000` with `gemini-2.5-flash` active and `installation_approved=false` on every result:

| Case | Actual Input Fixture | Expected Behaviour | Verdict / Agent State | Identified Equipment | Findings & Citations | Latency / Cost (`gemini-2.5-flash`) | Pass / Fail |
|---|---|---|---|---|---|---|---|
| **A** | `01_chiller_apex_ch401_correct_label.png` + `LOC-F4-PR-B` (`GENERAL_OBSERVATION`) | `VERIFIED_AGAINST_RECORDS` | `VERIFIED_AGAINST_RECORDS` (`COMPLETED`) | `APEX-CH-401` | `[]` · `IMG-CB136F1CC7BB`, `DOC-AUTH-DOC-MECH-004-Rev B` | `4117.02 ms` (`$0.0008771`) | **PASS** |
| **B** | `obs_01_nameplate.png` + `LOC-F3-UPS` (`INSTALLATION_CHECK`) | `MISMATCH_DETECTED` + schedule exposure | `MISMATCH_DETECTED` (`COMPLETED`) | `APEX-CH-401` | `FND-LOCATION_MISMATCH`, `FND-SCHEDULE_DEPENDENCY_EXPOSURE` | `2622.43 ms` (`$0.0015465`) | **PASS** |
| **C** | `02_chiller_apex_ch401_wrong_voltage.png` + `LOC-F4-PR-B` (`INSTALLATION_CHECK`) | `MISMATCH_DETECTED` (`voltage_v`) | `MISMATCH_DETECTED` (`COMPLETED`) | `APEX-CH-401` | `FND-SPECIFICATION_MISMATCH-voltage_v`, `FND-SCHEDULE_DEPENDENCY_EXPOSURE` | `4311.73 ms` (`$0.0008896`) | **PASS** |
| **D** | `obs_27_blurred.png` + `hint=UNKNOWN-TAG-9999` (`GENERAL_OBSERVATION`) | Abstain (`NEEDS_MORE_EVIDENCE`) | `NEEDS_MORE_EVIDENCE` (`AWAITING_EVIDENCE`) | `None` | `[]` · hint not treated as physical evidence | `4833.88 ms` (`$0.0013865`) | **PASS** |
| **E** | `obs_27_blurred.png` (`INSTALLATION_CHECK`) | Abstain (`AWAITING_EVIDENCE`) | `NEEDS_MORE_EVIDENCE` (`AWAITING_EVIDENCE`) | `None` | `[]` · requests nameplate & QR | `1720.73 ms` (`$0.0009165`) | **PASS** |
| **F** | `obs_01_nameplate.png` + `LOC-F4-PR-B` + `hint=APEX-UPS-104` | No silent unsafe approval | `VERIFIED_AGAINST_RECORDS` (`COMPLETED`) | `APEX-CH-401` | Physical nameplate (`APEX-CH-401`) correctly overrode unverified text hint (`APEX-UPS-104`); `installation_approved=false` | `1110.07 ms` (`$0.000859`) | **PASS** |
| **G** | `obs_01_nameplate.png` (no location, `INSTALLATION_CHECK`) | Pause requesting `location_marker` | `NEEDS_MORE_EVIDENCE` (`AWAITING_EVIDENCE`) | `APEX-CH-401` | `[]` · requests `location_marker` | `1474.04 ms` (`$0.0015415`) | **PASS** |
| **H** | `obs_23_delivery_label.png` + `LOC-F1-RECV` (`DELIVERY_RECEIVING`) | Grounded delivery check / review | `HUMAN_REVIEW_REQUIRED` (`AWAITING_HUMAN_REVIEW`) | `APEX-UPS-112` | `FND-LOCATION_MISMATCH`, `FND-SCHEDULE_DEPENDENCY_EXPOSURE` | `2491.63 ms` (`$0.0009944`) | **PASS** |
| **I** | `obs_24_delivery_label.png` + `LOC-F1-RECV` (`DELIVERY_RECEIVING`) | Grounded delivery check (no false verif) | `HUMAN_REVIEW_REQUIRED` (`AWAITING_HUMAN_REVIEW`) | `APEX-TRAN-113` | `FND-LOCATION_MISMATCH` | `2542.56 ms` (`$0.000994`) | **PASS** |
| **J** | `PROJECT-APEX` Document Authority (Case A) | Select approved `Rev B`, exclude drafts | `Rev B` selected | `APEX-CH-401` | Excluded `DOC-ELEC-009:Rev C (DRAFT_UNAPPROVED)` · `DOC-MECH-004` | Included in Case A | **PASS** |
| **K** | Resume `RUN-8B2FB99385` (Case G) with `06_qr_location_wrong_f3_ups.png` | `COMPLETED` `v2` `MISMATCH_DETECTED` | `MISMATCH_DETECTED` (`COMPLETED`, `v1→v2`) | `APEX-CH-401` | `FND-EQUIPMENT_CATEGORY_MISMATCH-category`, `FND-LOCATION_MISMATCH`, `FND-SCHEDULE_DEPENDENCY_EXPOSURE` | Resumed on same `RUN-ID` | **PASS** |
| **L** | `01_chiller_apex_ch401_correct_label.png` on `PROJECT-MERIDIAN` | Cross-project abstention (0 false verif) | `NEEDS_MORE_EVIDENCE` (`AWAITING_EVIDENCE`) | `None` | `[]` · `DOC-AUTH-DOC-MER-001-Rev A` | `2664.99 ms` (`$0.0008896`) | **PASS** |

---

## 4. Automated Regression & Integrity Results (Post-Final-Edit)

- **Backend Tests (`uv run --project backend pytest -q`):** **`39 passed`** in `11.65s` (0 failed, 0 skipped; includes `tests/integration/test_mcp_integration.py`).
- **Backend Lint (`uv run --project backend ruff check backend backend/tests`):** **`All checks passed!`**.
- **Dataset & Manifest Integrity (`uv run --project backend python scripts/validate_dataset.py`):** `[PROJECT-APEX] valid=True errors=0 nodes=353 edges=480`, `[PROJECT-MERIDIAN] valid=True errors=0 nodes=19 edges=34`, `Manifest seed=20261206 files=49`.
- **Frontend Unit Tests (`npm test` in `apps/web`):** **`2 passed`** (`src/App.test.tsx`).
- **Frontend TypeScript & Build (`npm run build` in `apps/web`):** **`tsc -b && vite build`** succeeded (`dist/assets/index-OYrlaCoI.js 528.64 kB`).
- **Playwright E2E (`E2E_BASE_URL=http://127.0.0.1:3000 E2E_SHOTS_DIR=docs/screenshots/redesign-v2 npx playwright test`):** **`3 passed (1.0m)`** across `argus.spec.ts` and `site-intelligence.spec.ts` (desktop, tablet, mobile `320px–1920px`, 0 console/network errors).
- **Smoke & MCP Demos (`make demo && make mcp-demo`):** Exited `0` (`OBS-BBFA1D8B59` / `INSP-E159BD7951`, `RUN-A57ADC9D2A` `v1→v2`, and `20` MCP tools with `gemini-2.5-flash` `HTTP 200 OK`).

---

## 5. Defect Fixed During Pre-Submission Pass

- **P1 — Collapsed Sidebar Logo Clipping (`apps/web/src/components/layout/AppShell.tsx`):** When collapsed to `w-[74px]`, horizontal `px-4` + `BrandMark` + `ChevronRight` clipped the `A` logo on the right edge. Fixed by stacking the logo and expand button vertically when collapsed (`flex-col items-center gap-2 px-2 py-3.5`), centering collapsed nav icons, and persisting `argus-sidebar-collapsed` in `localStorage`. Rebuilt `argus-web-1` and verified via Playwright bounding-box assertions + `docs/screenshots/final-release/sidebar-collapsed-fixed.png`.

---

## 6. Security, Video & Submission Readiness

- **Security:** `NO_SECRETS_IN_CODE` confirmed; `.env`, `.venv/`, `node_modules/`, `apps/web/dist/`, `data/*.db*`, `data/evidence/`, `submission/backups/`, `test-results/`, and `playwright-report/` are excluded via `.gitignore`.
- **Video (`submission/demo-video/ARGUS_DEMO_ROUGH_CUT.mp4`):** Verified via `ffprobe` at **`219.320000s` (`3m 39.32s`)**, `1280×720` H.264, `9,116,518 bytes`, `0` audio streams (silent rough cut). `manual-assets/voiceover.m4a` is **not yet present**.
- **Mandatory Remaining User Actions:**
  1. Record human narration (`submission/demo-video/manual-assets/voiceover.m4a`) following `DEMO_VIDEO_SCRIPT.md` and run `python3 submission/demo-video/assemble_video.py` → `ARGUS_KAYA_AI_DEMO_FINAL.mp4`.
  2. Supply team name, team member names, college affiliations, GitHub repo URL, and demo video URL in `README.md` Section 12 and Pitch Deck Slide 10.
  3. Push GitHub repo (`submission/release/GITHUB_PUBLISHING_GUIDE.md`), upload video, and submit Devpost entry (`submission/FINAL_SUBMISSION_CHECKLIST.md`).
