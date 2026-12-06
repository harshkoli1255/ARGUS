# ARGUS Manual Testing Guide (Frontend Walkthrough)

Open **`http://localhost:3000`** (Docker Compose) or **`http://127.0.0.1:5173`** (Vite dev).

## 5 Flagship Test Scenarios

### 1. Correct Equipment Verification (`GENERAL_OBSERVATION`)
- **Project:** `PROJECT-APEX` | **Intent:** `GENERAL_OBSERVATION`
- **Image:** `data/manual_test_kit/01_chiller_apex_ch401_correct_label.png`
- **Location Marker (optional):** `LOC-F4-PR-B`
- **Action:** Click **Start ARGUS Investigation**.
- **Expected:** `VERIFIED_AGAINST_RECORDS` (`installation_approved=false`), matched to `ASSET-APEX-CH-401` (`APEX-CH-401`), `model_number` and `voltage_v` matched.

### 2. Incorrect Installation Location (`INSTALLATION_CHECK`)
- **Project:** `PROJECT-APEX` | **Intent:** `INSTALLATION_CHECK`
- **Image:** `data/sample_projects/project_apex/observations/obs_01_nameplate.png` (or select from Sample Evidence Library -> **Equipment Nameplates**)
- **Location Marker:** `LOC-F3-UPS`
- **Action:** Click **Start ARGUS Investigation**.
- **Expected:** `MISMATCH_DETECTED`, findings `FND-LOCATION_MISMATCH` (`LOC-F3-UPS` vs planned `LOC-F4-PR-B`) and `FND-SCHEDULE_DEPENDENCY_EXPOSURE` (`ACT-APEX-032`, `ACT-ELEC-CH401`), plus grounded `EvidenceReference` citations.

### 3. Incorrect Technical Specification (`INSTALLATION_CHECK`)
- **Project:** `PROJECT-APEX` | **Intent:** `INSTALLATION_CHECK`
- **Image:** `data/manual_test_kit/02_chiller_apex_ch401_wrong_voltage.png`
- **Location Marker:** `LOC-F4-PR-B`
- **Action:** Click **Start ARGUS Investigation**.
- **Expected:** `MISMATCH_DETECTED`, finding `FND-SPECIFICATION_MISMATCH-voltage_v` (`208 V` observed vs `480 V` expected).

### 4. Missing or Ambiguous Evidence (`INSTALLATION_CHECK`)
- **Project:** `PROJECT-APEX` | **Intent:** `INSTALLATION_CHECK`
- **Image:** `data/sample_projects/project_apex/observations/obs_27_blurred.png` (from Sample Evidence Library -> **Blurred / Incomplete / Rotated**)
- **Location Marker:** *(leave blank)*
- **Action:** Click **Start ARGUS Investigation**.
- **Expected:** `NEEDS_MORE_EVIDENCE` (Agent state `AWAITING_EVIDENCE`), requesting missing `asset_tag` and `location_marker`.

### 5. Adaptive Evidence Submission & Resumption
- **Start:** Attach `obs_01_nameplate.png` with **blank** Location Marker and click **Start ARGUS Investigation** -> pauses in `AWAITING_EVIDENCE` requesting `location_marker`.
- **Resume:** Enter `LOC-F3-UPS` (or attach `data/manual_test_kit/06_qr_location_wrong_f3_ups.png`) and click **Resume `RUN-...`**.
- **Expected:** Investigation updates to `COMPLETED` (`v2`) with `MISMATCH_DETECTED` and `FND-LOCATION_MISMATCH`, preserving the original `RUN-...` ID and `v1`/`v2` history.

## Troubleshooting
- **Backend Unavailable Banner:** Ensure `docker compose ps` shows `argus-backend-1` healthy on `:8000` (`curl http://127.0.0.1:8000/ready`).
- **Project Missing:** Check `Select Project` dropdown in top bar (`PROJECT-APEX` / `PROJECT-MERIDIAN`).
- **Gemini Unavailable / Degraded:** Normal when `GEMINI_API_KEY` is unset or rate-limited; Tesseract OCR + OpenCV QR continue working locally.
- **Image Upload Rejected:** Ensure PNG/JPEG/WebP format `<= 10 MB`.
