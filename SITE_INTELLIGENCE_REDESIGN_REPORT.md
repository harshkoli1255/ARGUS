# Site Intelligence Redesign Report (Design Concept C)

**Target Route:** `/site-intelligence` (`http://localhost:3000/site-intelligence`)  
**Date:** 2026-12-06  

---

## 1. Root Cause of the Old Dark SVG Colour Scheme

Inspection of all five authoritative synthetic floor-plan SVGs (`floor_1_logistics.svg`, `floor_2_data_hall.svg`, `floor_3_electrical.svg`, `floor_4_mechanical.svg` in `data/sample_projects/project_apex/floorplans/` and `floor_1_meridian.svg` in `data/sample_projects/project_meridian/floorplans/`) confirmed that the dark appearance came from **hardcoded inline SVG attributes**:
- Dark navy canvas background: `fill="#0b1120"`
- Dark zone rectangles with bright cyan outlines: `fill="#111a2e" stroke="#22d3ee"`
- Yellow terminal-style marker pills: `fill="#0f172a" stroke="#f59e0b"` and `fill="#fcd34d"`
- Monospace typography (`font-family="monospace"`) across headers, notices, and equipment rows.

Because those SVG files are referenced by the evidence registry and dataset manifest, they were **not** overwritten or CSS-inverted.

---

## 2. New Visualization Design

A presentation-layer interactive **Logical Zone Map** (`apps/web/src/components/site/LogicalZoneMap.tsx`) was built using trusted React SVG elements derived strictly from validated `context.locations`, `context.assets`, and `inspections`:
- **Canvas & Blueprint Grid:** Soft off-white `#FAFBFD` background with a subtle `#E5E7EB` SVG `<pattern>` blueprint grid in light mode (and muted `#111827` / `#1F2937` in dark mode).
- **Zone Palette:**
  - Receiving areas: pastel mint (`#DFF5EC`)
  - Storage areas: pastel lavender (`#EDE9FE`)
  - Material staging: pastel amber (`#FFF2D6`)
  - Electrical areas: pastel blue (`#DFECFF`)
  - Mechanical / Data Hall areas: pastel cyan (`#DCEFF4`)
  - Confirmed discrepancies: soft coral (`#FDE7EC`)
- **Typography & Grounding:** `Plus Jakarta Sans` + `Inter` for room names and labels, `JetBrains Mono` only for location IDs, QR markers, and equipment tags, and an explicit `"Synthetic logical zone map — not to scale"` header without fabricated dimensions, doors, corridors, or live-tracking claims.

---

## 3. Design Skills Applied

- `emil-design-eng` & `choreograph`: 180ms `cubic-bezier(0.23, 1, 0.32, 1)` floor-switch crossfade, composite-only `transform`/`opacity` animations, `argus-press` tactile feedback, and `prefers-reduced-motion` compliance.
- `animation-performance`: Hardware-friendly zoom (`transform: scale(...)`) and non-layout-thrashing transitions.
- `ui-ux-pro-max`, `frontend-design`, & `web-design-guidelines`: Accessible contrast, `role="button"` + `tabIndex={0}` + `aria-pressed` keyboard support on every SVG zone, 40px–44px touch targets, and clear visual hierarchy.

---

## 4. Data & Evidence-Integrity Approach

- **Authoritative SVGs Preserved:** Zero edits to `data/sample_projects/**/floorplans/*.svg`, `evidence_registry.json`, or `dataset_manifest.json`.
- **View Source Plan:** Added `apps/web/src/components/site/SourcePlanModal.tsx` so users can inspect the unmodified authoritative `.svg` documents safely via `<img src="data:image/svg+xml..." />` (never `dangerouslySetInnerHTML`) with a clear *"Authoritative Source Document (Preserved)"* label.
- **No Fabricated Geometry:** Equipment items are listed logically inside each zone card and in the Selected Zone Details panel rather than placed at invented coordinates.

---

## 5. Files Modified / Added

- `apps/web/src/components/site/LogicalZoneMap.tsx` (new)
- `apps/web/src/components/site/SourcePlanModal.tsx` (new)
- `apps/web/src/pages/SiteIntelligencePage.tsx` (redesigned)
- `apps/web/e2e/site-intelligence.spec.ts` (new regression & screenshot suite)
- `apps/web/e2e/argus.spec.ts` (updated `/site-intelligence` assertions for the new map + source modal)

---

## 6. Interactive Features & Directory UX

- **Dynamic Segmented Floor Selector:** Automatically groups `context.locations` by floor with human-readable labels (e.g., `Floor 1 — Logistics & Receiving`, `Floor 1 — Receiving & Central Plant`), supporting all 4 Project APEX floors and both Project MERIDIAN floors without hardcoding.
- **Two-Way Zone Selection:** Clicking a zone in the SVG map highlights it (Indigo `#4F46E5` selection halo) and updates the directory + Selected Zone Details panel; selecting a zone in the directory highlights it on the map and switches floors if needed.
- **Map Controls:** Zoom Out, Zoom In, Reset/Fit View, Fullscreen toggle, and View Source Plan modal.
- **Directory & Details:** Search across room name, zone, location ID, floor, and QR marker; category icons for zones and equipment; confirmed discrepancy cards with observed vs. expected location and direct links to `/investigations/:id`; clear empty state for zones without planned equipment.

---

## 7. Theme Support

`SiteIntelligencePage.tsx` observes `document.documentElement`'s `.dark` class via `MutationObserver` and passes `isDark` to `LogicalZoneMap`, updating the blueprint canvas, zone fills, borders, legend swatches, and text immediately across **Light**, **Dark**, and **System** theme modes. Original source-plan previews remain unchanged inside the Source Plan modal.

---

## 8. Verification & Test Results

- **Dataset & Evidence Integrity (`uv run --project backend python scripts/validate_dataset.py`):**
  - `[PROJECT-APEX] valid=True errors=0 nodes=353 edges=480`
  - `[PROJECT-MERIDIAN] valid=True errors=0 nodes=19 edges=34`
  - `Manifest seed=20261206 files=49`
- **Backend Tests (`uv run --project backend pytest -q`):** `39 passed`
- **Backend Lint (`uv run --project backend ruff check backend backend/tests`):** `All checks passed!`
- **Frontend Unit Tests (`npm test` in `apps/web`):** `2 passed`
- **Frontend Build (`npm run build` in `apps/web`):** `tsc -b && vite build` clean (`dist/assets/index-PGshO2jh.js 528.29 kB`)
- **Playwright E2E (`E2E_BASE_URL=http://127.0.0.1:3000 E2E_SHOTS_DIR=docs/screenshots/redesign-v2 npx playwright test`):** `3 passed (49.8s)` — verified all 4 APEX floors, both MERIDIAN floors, project switching, zone click & keyboard/directory selection, search, zoom/reset, `View Source Plan` (`naturalWidth > 0`), Light/Dark/System themes, and zero horizontal overflow (`<= 4px`) across `320px`, `375px`, `390px`, `430px`, `768px`, `1024px`, `1440px`, and `1920px`.

---

## 9. Screenshots (`docs/screenshots/site-intelligence-redesign/`)

- `docs/screenshots/site-intelligence-redesign/apex-floor-1-light.png`
- `docs/screenshots/site-intelligence-redesign/apex-floor-2.png`
- `docs/screenshots/site-intelligence-redesign/apex-floor-3.png`
- `docs/screenshots/site-intelligence-redesign/apex-floor-4.png`
- `docs/screenshots/site-intelligence-redesign/meridian-site-map.png`
- `docs/screenshots/site-intelligence-redesign/selected-zone-details.png`
- `docs/screenshots/site-intelligence-redesign/site-intelligence-dark.png`
- `docs/screenshots/site-intelligence-redesign/site-intelligence-mobile.png`

---

## 10. Remaining Limitations

- Project records only define logical zone associations (not CAD room dimensions, doors, corridors, or physical X/Y equipment coordinates), so the map intentionally remains a **logical zone map (not to scale)** rather than a scaled architectural CAD drawing.
- Zones with more than 4 planned assets (such as `LOC-F3-DIST` with 7 assets) display the first 4 rows inside the SVG card with a `+3 more planned assets` indicator, while the full list is shown in the Selected Zone Details panel.
