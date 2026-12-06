# Speaker Notes — ARGUS (`ARGUS_Kaya_AI_Grand_Challenge_2026`)

## Slide 01 — ARGUS
- **Main Point:** Introduce ARGUS as the missing eyes of construction intelligence.
- **Narration:** Good day, judges. Amber knows what should be happening on a construction project. ARGUS — Adaptive Reasoning and Grounded Understanding System — gives construction AI the eyes and verification discipline to understand what is actually happening on site.
- **Transition:** Let us start with why this physical–digital context gap matters.

## Slide 02 — The Physical–Digital Context Gap
- **Main Point:** Equipment can be physically genuine yet contextually wrong.
- **Narration:** Consider a 480V chiller arriving on site. The chiller nameplate is authentic, but it is staged on Floor 3 in the UPS bay (`LOC-F3-UPS`) instead of Floor 4 Plant Room B (`LOC-F4-PR-B`). Because POs, specs, delivery logs, drawings, and schedules live in disconnected silos, checking a photo in isolation misses the contextual error.
- **Transition:** That exact gap is what ARGUS closes.

## Slide 03 — Meet ARGUS
- **Main Point:** Five-step grounded workflow (`Observe → Understand → Connect → Verify → Recommend`).
- **Narration:** ARGUS connects physical observations to authoritative project records before consequential installation proceeds, supporting site engineers, procurement leads, and supervisors.
- **Limitation:** Uses synthetic construction fixtures (`PROJECT-APEX`, `PROJECT-MERIDIAN`) rather than a live construction pilot.
- **Transition:** Let us walk through one verified end-to-end investigation.

## Slide 04 — From Observation to Decision
- **Main Point:** Real Phase 7.2 Case B wrong-location chiller investigation.
- **Narration:** Feeding `obs_01_nameplate.png` at wrong zone `LOC-F3-UPS` resolves `ASSET-APEX-CH-401` (`APEX-CH-401`, `SYNTH-CHX-1200`), detects `FND-LOCATION_MISMATCH` against planned `LOC-F4-PR-B`, surfaces downstream schedule exposure on `ACT-APEX-032` and `ACT-ELEC-CH401`, cites two grounded references, and keeps `installation_approved = false`.
- **Transition:** Why can't a simple multimodal LLM wrapper deliver this reliably?

## Slide 05 — Beyond an API Wrapper
- **Main Point:** Neuro-symbolic grounding + local fallback vs. prompt-only wrappers.
- **Narration:** In our six-image comparative test, Gemini-only hit two HTTP `503` errors and two false verifications — including verifying a blurry nameplate (`obs_27_blurred.png`). ARGUS combines Gemini vision with Tesseract OCR, OpenCV QR decoding, a NetworkX Evidence Graph, deterministic rules, and automatic fallback, achieving `0/6` errors and `0/6` false verifications.
- **Transition:** Let us look inside the engine.

## Slide 06 — Inside the ARGUS Intelligence Engine
- **Main Point:** Modular codebase architecture (`FastAPI`, `React`, `SQLite WAL`, `NetworkX`, `20-tool MCP`).
- **Narration:** Every upload undergoes magic-byte validation and EXIF/GPS stripping before hybrid perception and fusion. Fused attributes feed our NetworkX Evidence Graph and deterministic reasoning engine, orchestrated by a 12-state agent with Contextual Memory, a Human Review Queue, and a 20-tool MCP server.
- **Transition:** Next, watch what happens when evidence is incomplete.

## Slide 07 — Intelligence That Knows When to Ask
- **Main Point:** Adaptive pause-and-resume (`AWAITING_EVIDENCE` -> `COMPLETED`).
- **Narration:** When a nameplate arrives without a location marker, ARGUS pauses in `AWAITING_EVIDENCE` and requests `location_marker`. When the engineer supplies `LOC-F3-UPS`, the exact same `RUN-ID` resumes from `v1` to `v2` and produces `MISMATCH_DETECTED`.
- **Transition:** Now let us review our measured benchmarks.

## Slide 08 — Measured Intelligence
- **Main Point:** Honest, artifact-backed metrics with strict scope labels.
- **Narration:** Across 15 Phase 7.2 live scenarios (`240–456 ms` local mode), 22 corrected diagnostic scenarios (`0/14` false verifications, `16/16` semantically supported findings), and 6 developer generalization cases, ARGUS recorded zero false verifications. Our original `4/22` Partition C had nonexistent `APEX-SPLIT-*` tags and zero attributes, and independent team holdout remains pending.
- **Transition:** Finally, here is how ARGUS integrates with Amber.

## Slide 09 — Built for Amber
- **Main Point:** 20-tool `stdio` MCP interface tested with an independent client.
- **Narration:** ARGUS exposes `start_investigation`, `resume_investigation`, `get_investigation_status`, `get_investigation_trace`, and `analyze_schedule_impact` over standard MCP, returning Pydantic-validated JSON with citations. Direct proprietary Amber integration awaits authorized access.
- **Transition:** Let us close with our vision.

## Slide 10 — The Future of Construction Intelligence
- **Main Point:** Memorable closing & submission details.
- **Narration:** Construction intelligence should not stop at what is written in a document — it should understand what is happening on site. Thank you, and we welcome your questions.
