# Final Submission Checklist — ARGUS (`v1.0.0-rc.1`)

**Target Deadline:** December 6, 2026, 11:45 PM IST  
**Track:** Track 02 — Contextual Intelligence (Student Division)

---

## 1. Completed Technical Requirements
- [x] **Concept C Frontend & Interactive Site Intelligence:** Light-first SaaS UI (`apps/web/`), Light/Dark/System themes, and interactive `LogicalZoneMap` (`Floor 1–4` APEX, `Floor 1–2` MERIDIAN, preserved source SVG modal).
- [x] **Backend & Contextual Intelligence Engine:** FastAPI modular monolith (`backend/argus/`), zero-circular-reasoning entity resolution, NetworkX Construction Evidence Graph, abstention gates, and `installation_approved=false` safety gating.
- [x] **Live Docker Gemini + Local Fallback:** `docker compose ps` running locally (`http://127.0.0.1:3000` & `http://127.0.0.1:8000`); `/ready` `configured=true` (`gemini-2.5-flash`), live Docker image inference verified (`OBS-AA580E884B`), local Tesseract OCR + OpenCV QR fallback preserved.
- [x] **20-Tool MCP Server:** `argus.mcp.server` (`stdio` transport) verified via `make mcp-demo` and `tests/integration/test_mcp_integration.py`.
- [x] **Dataset & Evidence Integrity:** `scripts/validate_dataset.py` (`PROJECT-APEX` & `PROJECT-MERIDIAN` valid, `0` errors, `49` manifest files, `152` SHA-256 registry entries).
- [x] **Automated Regression Suite:** `39/39` `pytest`, `ruff check` clean, `2/2` Vitest, `tsc -b && vite build` clean, `3/3` Playwright E2E, `make demo` & `make mcp-demo` exited `0`.

## 2. Completed Submission Materials
- [x] **Final Screenshots (`21` PNGs):** `docs/screenshots/final-release/` + curated copies & hero thumbnail in `submission/screenshots/` (`devpost_thumbnail_hero.png`).
- [x] **README & Compliance Docs:** `README.md`, `FINAL_RELEASE_SYNCHRONIZATION_REPORT.md`, `submission/release/HACKATHON_COMPLIANCE_REPORT.md`, `submission/release/FINAL_CLAIMS_AUDIT.md`.
- [x] **Pitch Deck (10 Slides, Concept C):** `submission/pitch-deck/ARGUS_Kaya_AI_Grand_Challenge_2026.pptx` (with all 10 speaker notes preserved), `submission/pitch-deck/ARGUS_Kaya_AI_Grand_Challenge_2026.pdf`, and `submission/pitch-deck/previews/slide_01..10.png`.
- [x] **Demo Video Rough Cut & Captioned Fallback (`3m 39.32s`):** `submission/demo-video/ARGUS_DEMO_ROUGH_CUT.mp4` (silent rough cut for voiceover muxing) and `submission/demo-video/ARGUS_DEMO_CAPTIONED_FALLBACK.mp4` (burned-in captions fallback, `1280×720` H.264, `219.32s`), plus `DEMO_VIDEO_SCRIPT.md`, `ARGUS_DEMO_SUBTITLES.srt`, and `assemble_video.py`.
- [x] **Devpost Copy:** `submission/devpost/DEVPOST_PROJECT_DESCRIPTION.md`, `SHORT_DESCRIPTIONS.md`, `VIDEO_DESCRIPTION.md`, and `TECHNOLOGY_TAGS.md`.

## 3. Pending User Information (Do Not Fabricate)
- [ ] **Team Name** (if applicable)
- [ ] **Team Member Names** (`README.md` Section 12 & Pitch Deck Slide 10)
- [ ] **College / University Affiliation(s)** (`README.md` Section 12 & Pitch Deck Slide 10)
- [ ] **GitHub Repository URL** (Pitch Deck Slide 10 & Devpost)
- [ ] **Demo Video URL** (Pitch Deck Slide 10 & Devpost)
- [ ] **Hosted Application URL** *(optional — local Docker Compose quick-start is documented if not hosting publicly)*

## 4. Pending Human Narration
- [ ] Record ~3m 35s voiceover following `submission/demo-video/DEMO_VIDEO_SCRIPT.md` and `submission/demo-video/ARGUS_DEMO_SUBTITLES.srt`.
- [ ] Save audio to `submission/demo-video/manual-assets/voiceover.m4a` (or `.wav` / `.mp3`).
- [ ] Run `python3 submission/demo-video/assemble_video.py` to generate the narrated `submission/demo-video/ARGUS_KAYA_AI_DEMO_FINAL.mp4`.

## 5. GitHub Publication (User-Authorized)
- [ ] Fill team member names & affiliations in `README.md` and Slide 10.
- [ ] Follow `submission/release/GITHUB_PUBLISHING_GUIDE.md` (`git add`, `git status --short` sanity check, `git commit`, `git tag -a v1.0.0-rc.1`, `git remote add origin ...`, `git push -u origin main --tags`).

## 6. Video Upload
- [ ] Upload `submission/demo-video/ARGUS_KAYA_AI_DEMO_FINAL.mp4` (and `ARGUS_DEMO_SUBTITLES.srt`) to YouTube / Loom / Vimeo using `submission/devpost/VIDEO_DESCRIPTION.md`.

## 7. Final Devpost Submission
- [ ] Enter title, tagline, and description from `submission/devpost/SHORT_DESCRIPTIONS.md` and `DEVPOST_PROJECT_DESCRIPTION.md`.
- [ ] Upload `submission/screenshots/devpost_thumbnail_hero.png` and gallery screenshots from `submission/screenshots/`.
- [ ] Attach `submission/pitch-deck/ARGUS_Kaya_AI_Grand_Challenge_2026.pdf`, GitHub URL, and Demo Video URL.
- [ ] Submit before **December 6, 2026, 11:45 PM IST**.
