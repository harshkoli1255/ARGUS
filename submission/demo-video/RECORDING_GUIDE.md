# MacBook Recording Guide — ARGUS Demo Video

## 1. Prerequisites & App Startup
Ensure Docker Compose is running locally:
```bash
docker compose ps
# If stopped:
docker compose up -d
```
Verify readiness: `curl -sS http://127.0.0.1:8000/ready` -> `status: "ready"`, `projects_loaded: 2`.

## 2. Screen Recording Setup (macOS)
1. Open Chrome/Safari in a clean window sized to **1920×1080** (or full-screen 16:9).
2. Press **Cmd + Shift + 5** (or QuickTime Player -> **File → New Screen Recording**) and select the browser window + your microphone.
3. Keep terminal font size at **16–18 pt** for Scene 7 (`make mcp-demo`).

## 3. Exact Recording Sequence
- **Scene 1–2 (`0:00–0:45`):** Show `submission/pitch-deck/previews/slide_02.png`, then switch to `http://localhost:3000/` (Command Center).
- **Scene 3–5 (`0:45–2:45`):** Click **Start Investigation →**. Select `INSTALLATION_CHECK`, attach `obs_01_nameplate.png` from Sample Evidence Library -> **Equipment Nameplates**, type `LOC-F3-UPS` in Location Marker, and click **Start ARGUS Investigation**. Scroll through `MISMATCH_DETECTED`, grounded citations, `ACT-APEX-032`/`ACT-ELEC-CH401`, and `installation_approved=false`.
- **Scene 6 (`2:45–3:30`):** Refresh or open `/investigate`, attach `obs_01_nameplate.png` with **blank** Location Marker -> **Start ARGUS Investigation** (`AWAITING_EVIDENCE`). Enter `LOC-F3-UPS` and click **Resume `RUN-...`** -> `COMPLETED` (`v2`). Open **Agent Console** (`/agent-console`) to show tool trace.
- **Scene 7 (`3:30–4:00`):** Switch to terminal and run `make mcp-demo`, then show **Integration Hub** (`/integrations`).
- **Scene 8–9 (`4:00–4:45`):** Show **Evaluation Lab** (`/evaluation`), then close on `submission/pitch-deck/previews/slide_10.png`.

## 4. Optional Physical Smartphone Prop Segment
Print `data/manual_test_kit/ARGUS_PHYSICAL_TEST_KIT.pdf`, tape `01_chiller_apex_ch401_correct_label.png` + `04_qr_asset_apex_ch401.png` onto a cardboard box beside `06_qr_location_wrong_f3_ups.png`, film your phone capturing & uploading the photo, and splice into Scene 3 (`0:45–1:30`).
