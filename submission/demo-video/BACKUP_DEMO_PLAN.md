# Backup Demonstration Plan (Local OCR/QR Fallback)

If Gemini (`gemini-2.5-flash`) returns `503` or `GEMINI_API_KEY` is unavailable during recording:
1. **Confirm Local Mode:** Check `http://127.0.0.1:8000/ready` (`local_ocr.available=true`, `qr_decoder.available=true`, `degraded_local_mode=true`).
2. **Reliable Local Fixtures:** `obs_01_nameplate.png` (`ASSET-APEX-CH-401`), `obs_27_blurred.png` (`NEEDS_MORE_EVIDENCE`), and `data/manual_test_kit/01..06`.
3. **Disclosure:** Never present local OCR/QR execution as live Gemini multimodal inference; explain that automatic local fallback ensures zero workflow crashes (`0/6` errors in Phase 6).
4. **Pre-Recorded Backup:** Keep `submission/demo-video/clips/*.webm` and `docs/screenshots/final/*.png` ready.
