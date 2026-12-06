# Perception Evaluation Protocol — ARGUS Phase 2

## 1. Evaluation Script (`scripts/evaluate_perception.py`)
Evaluates the perception pipeline directly on the **32** observation images in `data/sample_projects/project_apex/observations/` (without reading filenames or scenario labels as inputs!) across available configurations:
- **Config A:** Local OCR + QR only
- **Config B:** Gemini Vision only (when `GEMINI_API_KEY` is configured and `--with-gemini` is passed)
- **Config C:** ARGUS Evidence Fusion (Local OCR + QR + Gemini Vision when enabled)

## 2. Measured Metrics
- Asset tag extraction rate
- Serial number extraction rate
- QR decoding rate
- Conflict detection count
- Schema validity & evidence reference validity
- Processing latency (ms) and estimated Gemini cost (USD)

## 3. Manual Smartphone Testing Procedure
1. Start the backend (`make backend`) and frontend (`make frontend`).
2. Print any QR location marker from `data/sample_projects/project_apex/observations/obs_13_qr_location.png` or a mock equipment nameplate.
3. Open `http://127.0.0.1:5173`, select **New Observation**, use **Camera Capture** or **Choose Files**, and inspect the real extracted attributes, quality report, and vertical-slice lookup.
