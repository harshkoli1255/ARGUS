# ARGUS UI/UX Redesign V2 Report (Design Concept C)

**Release Candidate:** `v1.0.0-rc.1`  
**Design Direction:** Design Concept C — *Construction Intelligence That Just Works*  
**Date:** 2026-12-06  

---

## 1. Summary of Changes

The ARGUS frontend (`apps/web/`) has been completely redesigned from a dark, developer-centric interface into a light-first (`#F8F9FC`), approachable, responsive SaaS workspace built around **Design Concept C**:

- **Typography & Brand Identity:** Added `Plus Jakarta Sans` (display headings), `Inter` (body copy), and `JetBrains Mono` (only for tags, IDs, and hashes) in `apps/web/index.html`, paired with a minimal geometric indigo `A` mark (`apps/web/public/argus-logo.svg`).
- **Color System & Theme Switcher:** Light theme default (`#F8F9FC` canvas, `#FFFFFF` cards, `#111827` primary ink, `#4F46E5` primary indigo accent, and soft pastel KPI tints), plus an interactive **Light / Dark / System** theme toggle persisted in `localStorage` (`apps/web/src/utils/labels.ts`, `apps/web/src/components/ui/Primitives.tsx`).
- **Human-Readable Labels:** Mapped internal enums (e.g., `VERIFIED_AGAINST_RECORDS` → *Verified Against Records*, `NEEDS_MORE_EVIDENCE` → *More Evidence Needed*, `AWAITING_MORE_EVIDENCE` → *Awaiting Evidence*) via `humanizeStatus()` in `apps/web/src/utils/labels.ts`, while preserving explicit `installation_approved=false` and non-clearance disclaimers.
- **Navigation & Mobile-First Ergonomics:** Grouped desktop sidebar (`Field Operations` and `Platform & Governance`), top bar with active project selector, theme switcher, and `+ New Investigation` CTA, plus a 5-tab mobile bottom navigation bar and slide-over drawer (`apps/web/src/components/layout/AppShell.tsx`).
- **Guided Investigator:** Redesigned `apps/web/src/pages/InvestigatorPage.tsx` with a 4-step `StepProgress` indicator (*Scope → Evidence → Verify → Results*), equipment-only privacy notice, fixture/photo uploader, live verification status, adaptive follow-up resume flow, and collapsible *What-If Location Simulator*.

---

## 2. Functional Bugs Fixed

### A. Broken SVG Floor Plans (`floor_1_logistics.svg`, `floor_3_electrical.svg`, `floor_1_meridian.svg`)
- **Root Cause:** Three synthetic SVG floorplans contained unescaped `&` characters in `<text>` labels (e.g., `Logistics & Receiving`), causing strict XML parsing failures (`xmlParseEntityRef`) when rendered as `image/svg+xml` / `data:image/svg+xml`.
- **Fix:** Escaped bare `&` characters to `&amp;` across all sample SVG floorplans in `data/sample_projects/` and validated all 5 SVGs with `xml.etree.ElementTree.parse`.
- **Verification:** Playwright E2E explicitly asserts `naturalWidth > 0` on `/site-intelligence` at both desktop (`1440x900`) and mobile (`390x844`) viewports, and visual inspection of `site-intelligence.png` and `site-intelligence-mobile.png` confirms all 3 zones render cleanly.

### B. Gemini Unavailable in Docker (`configured: false`)
- **Root Cause:** `docker-compose.yml` only loaded `.env.example` and did not pass host `.env` `GEMINI_API_KEY` into the backend container.
- **Fix:** Added `GEMINI_API_KEY: ${GEMINI_API_KEY:-}` under `backend.environment` in `docker-compose.yml` so Docker Compose injects the runtime key when `.env` is present without baking secrets into images or exposing them to the frontend.
- **Verification:** `curl -s http://127.0.0.1:8000/ready` in the running Docker stack returned `"configured": true`, `"model_name": "gemini-2.5-flash"`, and `"reason": "API key configured; ready for live requests."`.

### C. Misleading Green Banner on Evidence Explorer
- **Root Cause:** `apps/web/src/pages/EvidenceExplorerPage.tsx` showed a green `"No confirmed discrepancies in this inspection."` box whenever `findings.length === 0`, even when `status === "NEEDS_MORE_EVIDENCE"`.
- **Fix:** Checked `activeInsp.status === "VERIFIED_AGAINST_RECORDS"` before showing a positive message; for `NEEDS_MORE_EVIDENCE` (or other non-verified states), it now renders an amber notice: *"No discrepancies have been established yet. Additional evidence is required before verification can be completed."*

### D. Repeated Findings in Resolution Center
- **Root Cause:** `ResolutionCenterPage` in `apps/web/src/pages/OperationsPages.tsx` flat-mapped every inspection's findings into visually identical duplicate cards.
- **Fix:** Grouped findings by `(finding_id, asset_tag, summary)` with an occurrence count badge (e.g., `2 runs`), latest inspection ID, `v{result_version}`, formatted timestamp, and an expandable **Audit History** list preserving every inspection ID and version. Also deduplicated identical advisory plan actions.

---

## 3. Verification Results

All checks were executed against the updated codebase and rebuilt Docker Compose stack (`argus-backend-1` on `:8000`, `argus-web-1` on `:3000`):

- **Backend Unit & API Tests (`uv run --project backend pytest -q`):** `39 passed`
- **Backend Linter (`uv run --project backend ruff check backend backend/tests`):** `All checks passed!`
- **Independent MCP Integration (`uv run --project backend pytest tests/integration/test_mcp_integration.py -q`):** `1 passed`
- **Frontend Unit Tests (`npm test` in `apps/web`):** `2 passed` (`src/App.test.tsx`)
- **Frontend Typecheck & Production Build (`npm run build` in `apps/web`):** `tsc -b && vite build` clean (`dist/assets/index-DdF3PsRQ.js 495.40 kB`)
- **Playwright E2E (`E2E_BASE_URL=http://127.0.0.1:3000 E2E_SHOTS_DIR=docs/screenshots/redesign-v2 npx playwright test`):** `2 passed` across `mobile-375`, `tablet-768`, and `desktop-1440` viewports on all 12 routes with zero console errors, zero HTTP >= 400 responses, zero horizontal overflow (`<= 4px`), and floor plan `naturalWidth > 0`.

---

## 4. Captured Screenshots (`docs/screenshots/redesign-v2/`)

22 screenshots were captured and visually inspected:
- `command-center-desktop.png`, `command-center-dark.png`, `command-center-mobile.png`
- `investigator-upload-desktop.png`, `investigator-mismatch-result.png`, `investigator-evidence-request.png`, `investigator-resumed-result.png`, `investigator-mobile.png`
- `evidence-explorer.png`
- `site-intelligence.png`, `site-intelligence-mobile.png`
- `equipment-list.png`, `equipment-detail.png`
- `resolution-center.png`, `resolution-center-mobile.png`
- `review-queue.png`, `agent-console.png`, `investigation-result-mobile.png`
- `evaluation-lab.png`, `integration-hub.png`, `project-data.png`, `settings.png`

---

## 5. Outdated Dark-Theme Assets in `submission/` (Untouched)

Per feature-freeze and artifact preservation rules, `submission/` was **not** modified. The following assets in `submission/` still reflect the previous dark-theme UI and should be refreshed if re-recording or re-exporting before final submission:
- `submission/screenshots/` (`command-center-desktop.png`, `investigator-upload-desktop.png`, `investigator-mismatch-result.png`, `investigator-resumed-result.png`, `investigator-mobile.png`, `evidence-explorer.png`, `site-intelligence.png`, `agent-console.png`, `evaluation-lab.png`, `integration-hub.png`, `devpost_thumbnail_hero.png`)
- `submission/demo-video/clips/` (`clip_01_command_center.webm` through `clip_04_eval_and_mcp.webm`) and `submission/demo-video/ARGUS_DEMO_ROUGH_CUT.mp4`
- `submission/pitch-deck/ARGUS_Kaya_AI_Grand_Challenge_2026.pptx`, `ARGUS_Kaya_AI_Grand_Challenge_2026.pdf`, and `submission/pitch-deck/previews/slide_01.png`–`slide_10.png`
