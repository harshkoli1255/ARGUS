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


def _extract_tesseract(gray_img) -> tuple[str, list[str], float | None]:
    """Run Tesseract on a preprocessed grayscale image and return text, words, mean_conf."""
    data = pytesseract.image_to_data(gray_img, output_type=Output.DICT, config="--psm 6")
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
    raw_text = pytesseract.image_to_string(gray_img, config="--psm 6").strip()
    mean_conf = round(sum(confs) / len(confs), 3) if confs else None
    return raw_text, words, mean_conf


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
        best_text, best_words, best_conf = _extract_tesseract(gray)
        best_score = (best_conf or 0.0) * max(1, min(len(best_words), 12))

        # Non-generative CLAHE + adaptive threshold fallback for low-light/glare photos
        if (best_conf or 0.0) < 0.65 or len(best_words) < 4:
            clahe = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8)).apply(gray)
            _, otsu = cv2.threshold(clahe, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            c_text, c_words, c_conf = _extract_tesseract(otsu)
            c_score = (c_conf or 0.0) * max(1, min(len(c_words), 12))
            if c_score > best_score:
                best_text, best_words, best_conf = c_text, c_words, c_conf
                best_score = c_score
                preprocessing.extend(["clahe", "otsu_threshold"])

        # Orientation fallback when mobile portrait/landscape rotation degrades OCR
        if (best_conf or 0.0) < 0.55 and len(best_words) < 4:
            for rot_name, rot_code in (
                ("rotate_90", cv2.ROTATE_90_CLOCKWISE),
                ("rotate_270", cv2.ROTATE_90_COUNTERCLOCKWISE),
                ("rotate_180", cv2.ROTATE_180),
            ):
                rotated = cv2.rotate(gray, rot_code)
                r_text, r_words, r_conf = _extract_tesseract(rotated)
                r_score = (r_conf or 0.0) * max(1, min(len(r_words), 12))
                if r_score > best_score * 1.15 and len(r_words) >= 3:
                    best_text, best_words, best_conf = r_text, r_words, r_conf
                    best_score = r_score
                    preprocessing.append(rot_name)

        return OCRResult(
            image_id=image_id,
            provider_available=True,
            provider_name="tesseract",
            raw_text=best_text,
            word_count=len(best_words),
            heuristic_mean_confidence=best_conf,
            preprocessing_applied=preprocessing,
        )
    except Exception as exc:  # noqa: BLE001
        return OCRResult(
            image_id=image_id,
            provider_available=True,
            provider_name="tesseract",
            error=f"OCR execution failed: {exc}",
        )
