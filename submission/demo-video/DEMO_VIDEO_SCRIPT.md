# Demo Video Voiceover Script — ARGUS (~470 Words, 3m 39s Synchronized to `ARGUS_DEMO_ROUGH_CUT.mp4`)

- **0:00–0:18 (Scene 1 — Title & The Physical–Digital Context Gap | `slide_01` + `slide_02`):**
  Good day, judges. Construction teams track purchase orders, engineering specifications, delivery logs, drawings, and schedules across disconnected systems. Yet on site, a piece of equipment can carry a completely valid nameplate while sitting in the wrong zone. Amber knows what should be happening in digital records. ARGUS — Adaptive Reasoning and Grounded Understanding System — understands what is actually happening on site.

- **0:18–0:40 (Scene 2 — Concept C Command Center & Themes | `clip_01_command_center`):**
  The redesigned Concept C Command Center gives site engineers an approachable, mobile-ready workspace. At a glance, teams see tracked equipment, verified records, items needing human review, and active findings — with full Light and Dark theme support.

- **0:40–1:24 (Scene 3 — Guided Investigator: Location Mismatch & Schedule Exposure | `clip_02_flagship_mismatch`):**
  Let us run a live inspection in Project APEX. In the guided Investigator, we enter a user-supplied location marker `QR-APEX-F3-UPS` (distinct from independently captured physical QR marker evidence), attach `obs_01_nameplate.png`, and click Start Investigation. This is not a single-prompt LLM wrapper: ARGUS strips EXIF metadata, extracts `APEX-CH-401` and model `SYNTH-CHX-1200` via live Gemini 2.5 Flash vision corroborated with local Tesseract OCR, and verifies against our NetworkX Construction Evidence Graph. ARGUS detects `FND-LOCATION_MISMATCH` — observed on Floor 3 UPS Room versus planned Floor 4 Plant Room B — and surfaces downstream schedule exposure on `ACT-APEX-032` and `ACT-ELEC-CH401`, while keeping `installation_approved` set to `false`.

- **1:24–1:57 (Scene 4 — Evidence Explorer & Interactive Site Intelligence | `clip_03_site_and_evidence`):**
  In Evidence Explorer, every finding resolves directly to SHA-256 hashed project records. In Site Map, our interactive Concept C Logical Zone Map displays pastel-coded zones across all floors — highlighting confirmed discrepancies in soft coral — while preserving the original authoritative SVG documents under View Source Plan.

- **1:57–2:34 (Scene 5 — Adaptive Evidence Request & Resumption | `clip_04_adaptive_resume`):**
  When a site engineer uploads a blurred photo (`obs_27_blurred.png`), ARGUS refuses to guess. It pauses in `AWAITING_EVIDENCE` and specifically requests a clear nameplate and zone QR marker. Once supplemental evidence is attached and we click Resume, the exact same `RUN-ID` updates from version 1 to version 2, with the complete tool trace visible in Agent Activity.

- **2:34–3:11 (Scene 6 — MCP Integration, Review & Benchmarks | `clip_05_mcp_terminal` + `clip_05_eval_and_mcp`):**
  Running `make mcp-demo` with an independent `stdio` MCP client discovers all 20 registered tools and returns citation-backed JSON, while direct Kaya Amber API integration awaits authorized access. In Findings, Human Review, and Benchmarks, every metric is transparently scoped alongside grouped audit history.

- **3:11–3:39 (Scene 7 — Controlled Benchmark & Closing | `slide_05` + `slide_08` + `slide_10`):**
  In our 6-image controlled benchmark, raw Gemini-only hit 2 upstream 503 errors and 2 false verifications, whereas Full Hybrid ARGUS completed all six benchmark cases without terminal execution failures and achieved zero false verifications, using automatic local OCR/QR fallback when upstream Gemini failed. Construction intelligence should ground every decision in real site evidence. Thank you.
