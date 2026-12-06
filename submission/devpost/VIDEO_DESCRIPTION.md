# Video Title & Description — ARGUS Demo

## Video Title
**ARGUS — The Missing Eyes of Construction Intelligence (Kaya AI Grand Challenge 2026 | Track 02)**

## Video Description
ARGUS (Adaptive Reasoning and Grounded Understanding System) bridges physical construction-site observations and digital project records.

"Amber knows what should be happening. ARGUS understands what is actually happening."

In this demonstration (using the `PROJECT-APEX` synthetic construction environment):
- **0:00** — The physical–digital context gap in construction
- **0:18** — Concept C Command Center, KPIs & Light/Dark theme support
- **0:40** — Live wrong-location chiller investigation (`ASSET-APEX-CH-401` at `LOC-F3-UPS` vs planned `LOC-F4-PR-B`, grounded citations, downstream schedule exposure `ACT-APEX-032` & `ACT-ELEC-CH401`, `installation_approved=false`)
- **1:24** — Evidence Explorer & Interactive Site Intelligence (Floor 1–4 logical zone maps + preserved source SVG modal)
- **1:57** — Adaptive intelligence: pausing in `AWAITING_EVIDENCE` when evidence is blurred, resuming the same `RUN-ID` (`v1 -> v2`), and inspecting the Agent Execution Trace
- **2:34** — Findings, Human Review Queue, Evaluation Benchmarks & 20-tool `stdio` MCP client demonstration (`make mcp-demo`)
- **3:11** — Controlled 6-image benchmark & measured safety (`0` false verifications across diagnostic & live suites; original `4/22` fixture limitation & pending blind holdout disclosed)

Built with: Python, FastAPI, React, TypeScript, Gemini 2.5 Flash, Tesseract OCR, OpenCV QR, NetworkX, SQLite, MCP, Docker.
