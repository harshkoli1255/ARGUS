"""Modular local OCR provider using Tesseract (pytesseract) with bounded preprocessing."""

import shutil
from pathlib import Path

import cv2
import pytesseract
from pytesseract import Output

from argus.schemas.inspection import OCRResult


def is_tesseract_available() -> bool:
    """Return True if the tesseract binary is discoverable on PATH."""
    return shutil.which("tesseract") is not None


def run_local_ocr(
    image_path: Path,
    image_id: str,
    enhanced_path: Path | None = None,
) -> OCRResult:
    """Extract raw text and heuristic confidence from an image using Tesseract."""
    if not is_tesseract_available():
        return OCRResult(
            image_id=image_id,
            provider_available=False,
            provider_name="tesseract",
            error="tesseract binary not found on PATH. Install via 'brew install tesseract' (macOS) or 'apt-get install tesseract-ocr' (Docker).",
        )

    target = enhanced_path if (enhanced_path and enhanced_path.is_file()) else image_path
    img = cv2.imread(str(target))
    if img is None:
        return OCRResult(
            image_id=image_id,
            provider_available=True,
            provider_name="tesseract",
            error=f"Could not read image '{target.name}' for OCR.",
        )

    preprocessing = ["grayscale", "upscale_if_small"]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape[:2]
    if w < 600:
        scale = 2.0
        gray = cv2.resize(gray, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_CUBIC)
    else:
        preprocessing = ["grayscale"]

    try:
        data = pytesseract.image_to_data(gray, output_type=Output.DICT, config="--psm 6")
        words: list[str] = []
        confs: list[float] = []
        for txt, conf_raw in zip(data.get("text", []), data.get("conf", []), strict=False):
            cleaned = (txt or "").strip()
            if cleaned:
                words.append(cleaned)
                try:
                    c_val = float(conf_raw)
                    if c_val >= 0:
                        confs.append(c_val / 100.0)
                except (TypeError, ValueError):
                    pass

        raw_text = pytesseract.image_to_string(gray, config="--psm 6").strip()
        mean_conf = round(sum(confs) / len(confs), 3) if confs else None
        return OCRResult(
            image_id=image_id,
            provider_available=True,
            provider_name="tesseract",
            raw_text=raw_text,
            word_count=len(words),
            heuristic_mean_confidence=mean_conf,
            preprocessing_applied=preprocessing,
        )
    except Exception as exc:  # noqa: BLE001
        return OCRResult(
            image_id=image_id,
            provider_available=True,
            provider_name="tesseract",
            error=f"OCR execution failed: {exc}",
        )
