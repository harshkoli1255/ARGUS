# Short Submission Descriptions — ARGUS

## One-Line Tagline
**ARGUS — The missing eyes of construction intelligence.** *(Amber knows what should be happening. ARGUS understands what is actually happening.)*

## ~50-Word Description
ARGUS is an evidence-grounded multimodal contextual intelligence agent for construction sites. Combining Gemini 2.5 Flash, Tesseract OCR, OpenCV QR decoding, a NetworkX Evidence Graph, and deterministic verification, ARGUS connects site photos to digital project records to catch wrong-location, wrong-spec, and unapproved-revision equipment before installation—exposed via a 20-tool MCP server.

## ~100-Word Summary
Construction rework often happens when physically genuine equipment is staged in the wrong bay, carries the wrong rating, or violates an unapproved drawing revision. **ARGUS (Adaptive Reasoning and Grounded Understanding System)** bridges physical site observations and digital project records. It sanitizes uploaded photos (stripping EXIF/GPS), extracts equipment and zone identifiers via hybrid Gemini 2.5 Flash + local OCR/QR perception, verifies specs, revisions, deliveries, and CPM schedule dependencies deterministically, and pauses in `AWAITING_EVIDENCE` rather than guessing when critical facts are missing. Verified with `39/39` tests, `0` false verifications across diagnostic suites, and a 20-tool `stdio` MCP server.

## ~250-Word Technical Summary
**ARGUS** is a modular construction contextual intelligence platform built with FastAPI, React 19/TypeScript, SQLite WAL, NetworkX, and the Model Context Protocol (`argus.mcp.server`). Unlike single-prompt LLM wrappers that hallucinate on blurry images or fail on upstream `503` errors, ARGUS pairs `gemini-2.5-flash` vision with local `Tesseract 5.5.0` OCR and `OpenCV` QR decoding behind a multi-source evidence fusion layer. Identity resolution uses exact and RapidFuzz matching strictly on equipment tags, serials, and models—never circularly using expected location. Resolved assets are verified against a `NetworkX` Construction Evidence Graph covering approved vs. draft document revisions, unit-aware technical tolerances, multi-shipment PO/delivery balances, intent-aware spatial zones, and CPM schedule prerequisites. A 12-state adaptive orchestrator (`AgentRunState`) persists investigations in SQLite, requests missing evidence (`AWAITING_EVIDENCE`), resumes the same `RUN-ID` upon supplemental upload, and escalates conflicts to a Human Review Queue (`installation_approved` is always `false`). Across `22` corrected diagnostic scenarios (`0/14` false verifications, `16/16` semantically supported findings), `6` developer generalization cases, and `15` Phase 7.2 live scenarios (`240–456 ms` local mode), ARGUS achieved zero false verifications, while preserving our historical `4/22` defective-fixture baseline and keeping independent blind holdout and direct Amber integration honestly marked pending.

## GitHub Repository Description
Evidence-grounded multimodal construction contextual intelligence agent (FastAPI, React, Gemini 2.5 Flash, Tesseract OCR, OpenCV QR, NetworkX, 20-tool MCP).

## Project Thumbnail Caption
ARGUS Investigator detecting a wrong-zone chiller discrepancy (`LOC-F3-UPS` vs planned `LOC-F4-PR-B`) with grounded citations and schedule exposure (`PROJECT-APEX` synthetic environment).
