# Demo Video Storyboard — ARGUS (Target: 4m 45s)

| Scene | Time | Duration | Visual / Screen Action | Core Message |
|---|---|---|---|---|
| **1. The Problem** | `0:00–0:25` | 25s | Opening card + Slide 02 (`slide_02.png`) showing Chiller `APEX-CH-401` on Floor 3 vs 6 record silos | Physically valid equipment can still be contextually wrong. |
| **2. Introducing ARGUS** | `0:25–0:45` | 20s | Slide 01 (`slide_01.png`) -> Live Command Center (`http://localhost:3000/`) | *"Amber knows what should be happening. ARGUS understands what is actually happening."* |
| **3. Physical Observation** | `0:45–1:30` | 45s | Investigator (`/investigate`): select `PROJECT-APEX`, `INSTALLATION_CHECK`, attach `obs_01_nameplate.png`, enter `LOC-F3-UPS` | *(Optional B-roll slot for smartphone prop capture from `ARGUS_PHYSICAL_TEST_KIT.pdf`)* |
| **4. Contextual Intelligence** | `1:30–2:15` | 45s | Click **Start ARGUS Investigation** -> live `MISMATCH_DETECTED`, `ASSET-APEX-CH-401`, `FND-LOCATION_MISMATCH` | Hybrid perception + Evidence Graph + deterministic rules (not a prompt wrapper). |
| **5. Evidence & Customer Value** | `2:15–2:45` | 30s | Scroll findings, `EvidenceReference` citations, `ACT-APEX-032`/`ACT-ELEC-CH401` schedule exposure, `installation_approved=false` | Catch discrepancies before consequential installation work proceeds. |
| **6. Adaptive Intelligence** | `2:45–3:30` | 45s | Start `obs_01_nameplate.png` w/ blank location -> `AWAITING_EVIDENCE` -> supply `LOC-F3-UPS` -> Resume same `RUN-ID` (`v1 -> v2`) + Agent Console trace | ARGUS refuses to guess when critical evidence is missing. |
| **7. MCP Integration** | `3:30–4:00` | 30s | Terminal `make mcp-demo` + Integration Hub (`/integrations`) showing 20 tools & JSON output | Standard `stdio` MCP ready for Amber (direct Amber access awaiting authorization). |
| **8. Measured Intelligence** | `4:00–4:30` | 30s | Evaluation Lab (`/evaluation`): `15/15` live local (`240–456 ms`), `22/22` diagnostic C2 (`0/14` false verifs), `6/6` dev regression, `39/39` pytest, original `4/22` & pending holdout disclosed | Verified safety, local fallback resilience, and transparent metrics. |
| **9. Closing Vision** | `4:30–4:45` | 15s | Closing card (`slide_10.png`) w/ ARGUS logo & Track 02 info | *"Construction intelligence should understand not only what is written in project documents, but also what is happening on site."* |
