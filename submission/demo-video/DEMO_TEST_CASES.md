# Demo Test Cases — ARGUS

## Case 1: Flagship Wrong-Location Chiller (`PROJECT-APEX`)
- **Intent:** `INSTALLATION_CHECK`
- **Image:** `data/sample_projects/project_apex/observations/obs_01_nameplate.png`
- **Location Marker:** `LOC-F3-UPS`
- **Verified Output:** `MISMATCH_DETECTED`, `ASSET-APEX-CH-401`, `FND-LOCATION_MISMATCH` (`LOC-F3-UPS` vs `LOC-F4-PR-B`), `FND-SCHEDULE_DEPENDENCY_EXPOSURE` (`ACT-APEX-032`, `ACT-ELEC-CH401`), `installation_approved=false`.

## Case 2: Adaptive Pause & Resume (`PROJECT-APEX`)
- **Pass 1:** `INSTALLATION_CHECK`, `obs_01_nameplate.png`, **blank** Location Marker -> `AWAITING_EVIDENCE` (`NEEDS_MORE_EVIDENCE`, requests `location_marker`).
- **Pass 2:** Supply `LOC-F3-UPS` and click **Resume `RUN-...`** -> `COMPLETED` (`v2`, `MISMATCH_DETECTED`), same `RUN-ID` preserved.
