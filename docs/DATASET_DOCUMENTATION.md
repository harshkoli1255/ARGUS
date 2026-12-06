# Dataset Documentation — Synthetic Construction Environments

> **Synthetic Data Notice:** All projects, assets, vendors, serial numbers, schedules, and drawings in `data/sample_projects/` are 100% fictional synthetic fixtures created for ARGUS development and evaluation. They are **not** real customer deployments.

## 1. Synthetic Construction Projects
- **`PROJECT-APEX` (`data/sample_projects/project_apex/`):** Synthetic Data Center Campus (`30` equipment assets across Chillers, CRAHs, Centrifugal Pumps, Switchgear, UPS, Transformers, Server Racks, Distribution Cabinets; `12` site locations across 4 floors; `4` controlled documents; `40` schedule activities with DAG dependencies; purchase orders and delivery receipts).
- **`PROJECT-MERIDIAN` (`data/sample_projects/project_meridian/`):** Synthetic Hospital MEP Wing (`2` equipment assets, `4` locations, specifications, PO/delivery records, and schedule activities) used to test cross-project isolation and unseen-project generalization.
- **Total:** `2` projects, `32` equipment assets, `152` SHA-256-verified evidence registry entries (`0` missing, `0` hash mismatches).

## 2. Generated Observation Image Fixtures (`observations/`)
`32` programmatically rendered and augmented synthetic PNGs (`obs_01_nameplate.png` .. `obs_32_label_variant_b.png`) covering:
- Clear equipment nameplates, QR location markers (`QR-APEX-*`), QR asset tags, packaging/delivery labels, blurred/rotated/partial/low-light variants, and label format variations.
- Manifest & SHA-256 hashes recorded in `observations_manifest.json`.
- No real smartphone photographs or personal data are included.

## 3. Supplying New Project Data
Judges or teammates can add new synthetic projects under `data/sample_projects/` following the `ProjectContextBundle` JSON schema (`backend/argus/schemas/domain.py`) and upload new physical images via the Investigator UI (`POST /api/v1/projects/{project_id}/observations`) or `scripts/score_holdout.py`.
