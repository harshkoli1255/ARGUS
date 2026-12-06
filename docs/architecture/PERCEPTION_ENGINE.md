# Perception Engine Architecture — ARGUS Phase 2

## 1. Pipeline Overview
```
Uploaded Image Bytes (JPEG / PNG / WebP)
  -> ImageIngestionService (size/pixel limits, decompression-bomb guard, EXIF transpose, metadata strip, SHA-256)
  -> ImageQualityReport (resolution, Laplacian blur, brightness, contrast, non-generative enhanced copy)
  -> QRDecoder (OpenCV QRCodeDetector, multi-QR, rotated, untrusted payload validation)
  -> LocalOCR (Tesseract via pytesseract, raw text + heuristic confidence)
  -> GeminiVisionExtractor (google-genai structured output, anti-leakage prompt, optional degraded mode)
  -> AttributeParser & Normalization (Decimal-safe units, cautious ID normalization)
  -> EvidenceFusion (source-lineage tracking, CORROBORATED vs CONFLICTING)
  -> HeuristicConfidence & Adaptive EvidenceRequests
  -> VerticalSliceContextMatch (exact unambiguous asset lookup; never grants installation approval)
  -> SQLite Persistence (observations, observation_evidence, audit_events)
```

## 2. Anti-Leakage & Trust Rules
- Perception never receives expected project specifications during extraction.
- Agreement between OCR and Gemini on the **same image** is marked `CORROBORATED` with an explicit note that it is not statistically independent.
- Conflicting QR vs. nameplate vs. multi-image values are preserved as `CONFLICTING` (`HUMAN_REVIEW_REQUIRED`).
- `ConfidenceAssessment.is_calibrated` is always `False`.
