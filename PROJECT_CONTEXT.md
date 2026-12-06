# PROJECT_CONTEXT.md — ARGUS Authoritative Specification

## 1. Identity & Mission
- **Project Name:** ARGUS — Adaptive Reasoning and Grounded Understanding System
- **Event:** The Dawn of Superintelligence — Kaya AI Grand Challenge, Edition 2
- **Track:** Track 02 — Contextual Intelligence (Awareness)
- **Division:** Student
- **Round 1 Submission Deadline:** December 6, 2026, 11:45 PM IST
- **Core Positioning:** *"Amber knows what should be happening. ARGUS understands what is actually happening."*

ARGUS is an evidence-grounded multimodal contextual intelligence agent that bridges digital construction project records (purchase orders, delivery receipts, specifications, drawings, floor plans, schedules) and physical construction-site reality. It complements Kaya AI's Amber orchestration agent rather than replacing it.

## 2. Target Users & Primary Workflow
**Primary Users:**
- Construction site engineers
- Site superintendents
- Procurement managers
- Data center construction project managers
- Equipment inspection teams

**Primary Workflow:**
Before equipment is installed, ARGUS evaluates physical site observations against intended assets, approved specifications, installation locations, and schedule prerequisites. When discrepancies or missing evidence are found, ARGUS explains the issue with traceable citations, identifies downstream schedule consequences from recorded dependencies, and recommends an appropriate next action. ARGUS never issues unsupported engineering or safety clearances.

## 3. Six-Layer Intelligence Architecture
1. **Perception Intelligence:** Equipment image understanding, nameplate/identifier extraction, QR/barcode decoding, structured document extraction, evidence quality assessment, extensible voice observation support.
2. **Contextual Intelligence:** Retrieval of construction records, linking observations to PO lines, equipment records, specifications, drawings, and schedules; entity resolution across inconsistent identifiers; contradiction and gap detection.
3. **Spatial Intelligence:** Asset location reasoning using explicit markers, floor plans, and records; separation of planned, observed, and last-known locations; strict abstention when spatial evidence is insufficient.
4. **Reasoning Intelligence:** Neuro-symbolic verification comparing observed vs. expected attributes, unit normalization, outdated revision detection, recorded schedule dependency impact analysis, grounded action recommendations.
5. **Evidence and Trust Intelligence:** Finding-level citations, provenance and content hashing, explainable heuristic confidence (never raw LLM probabilities), contradiction detection, human review queues, persistent audit trails.
6. **Adaptive Agent Intelligence:** Bounded state-machine execution, missing-evidence identification, pause/resume inspection workflows, persistent workflow state, and MCP tool exposure.

## 4. Judging Criteria (Official Weights)
- **Accuracy:** 40%
- **Customer Value:** 30%
- **Trustworthiness:** 20%
- **Build Quality:** 10%

## 5. Non-Negotiable Engineering Boundaries
- No hardcoded inspection results, demo answers, or scenario-specific branches.
- No fabricated evaluation numbers, citations, vendors, or real-world product model numbers.
- All synthetic records (starting with **Project APEX**) must be clearly labeled as synthetic.
- Simulated Amber integration via MCP test clients must never be presented as live Kaya API integration.
- No personal data collection or tracking of real individuals; strip unnecessary image metadata.
- Treat uploaded documents and model outputs as untrusted inputs; validate all structured schemas.
- `VERIFIED_AGAINST_RECORDS` means records match available observations; it is **not** an engineering or safety clearance.

## 6. Phased Delivery
- **Phase 0 (Current):** Repository foundation, authoritative docs, compliance matrix, core Pydantic data contracts, SQLite persistence, `ProjectContextProvider` + `LocalProjectContextProvider`, Project APEX minimal foundation fixture, working MCP server + independent MCP client test, configurable Gemini provider abstraction, minimal FastAPI + React/Vite connectivity, tests, and Phase 0 report.
- **Phase 1+:** Full perception pipeline, neuro-symbolic matching and verification engine, spatial floor-plan grounding, adaptive evidence-request state machine, full Project APEX dataset + held-out evaluation suite, and Industrial Command Center UI.
