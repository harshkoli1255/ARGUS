# Spatial Context Foundation

## 1. Floor & Zone Hierarchy (Project APEX)
- **Floor 1 — Logistics & Receiving:** `LOC-F1-RECV`, `LOC-F1-STOR`, `LOC-F1-STAGE`
- **Floor 2 — Data Hall:** `LOC-F2-HALL-A`, `LOC-F2-COOL`, `LOC-F2-MECH`
- **Floor 3 — Electrical Infrastructure:** `LOC-F3-UPS`, `LOC-F3-SWGR`, `LOC-F3-DIST`
- **Floor 4 — Mechanical Plant:** `LOC-F4-PR-B`, `LOC-F4-PUMP`, `LOC-F4-COOL`

## 2. Planned vs. Observed Locations
- `EquipmentAsset.planned_location_id` (graph edge `ASSIGNED_TO_LOCATION`) is strictly separated from `last_known_location_id` (`OBSERVED_AT_LOCATION`).
- An equipment photo alone never establishes location; location claims require explicit contextual evidence such as a scanned QR marker (`QR-APEX-*`), user-confirmed zone, or delivery/staging record.
- Logical SVG floor plans (`floorplans/*.svg`) and functional QR location markers (`observations/obs_13..18_qr_location.png`) contain zero personal data or real GPS coordinates.
