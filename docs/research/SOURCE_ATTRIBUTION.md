# Source Attribution & Provenance

- **Canonical & Document Fixtures:** 100% synthetic data authored for Project APEX and Project MERIDIAN via `scripts/generate_dataset.py` (seed `20261206`). No real-world commercial vendors, proprietary datasheets, or customer records are used.
- **Observation Images (`data/sample_projects/project_apex/observations/`):**
  - `obs_01..12_nameplate.png`: Programmatically rendered synthetic nameplates (Pillow).
  - `obs_13..22_qr_*.png`: Functional synthetic QR location/asset markers (`qrcode` + Pillow).
  - `obs_23..26_delivery_label.png`: Programmatically rendered synthetic packaging labels.
  - `obs_27..30_*.png`: Programmatically augmented synthetic images (Gaussian blur, rotation, partial crop, low-light/low-res).
  - `obs_31..32_label_variant_*.png`: Programmatically rendered conflicting-attribute variants.
- **Privacy:** Zero real individuals, faces, personal metadata, or real GPS coordinates appear anywhere in the dataset.
- **Physical Test Props (Planned):** Team smartphone photographs of printed QR markers and mock equipment labels will be added with explicit `physical_test_prop` provenance in `observations_manifest.json`.
