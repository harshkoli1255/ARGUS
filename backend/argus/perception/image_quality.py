"""Image quality assessment and controlled non-generative preprocessing."""

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageEnhance

from argus.schemas.inspection import ImageQualityReport


@dataclass(frozen=True)
class QualityThresholds:
    """Configurable thresholds for image quality assessment."""

    min_width: int = 320
    min_height: int = 160
    blur_laplacian_var_min: float = 45.0
    dark_brightness_max: float = 55.0
    overexposed_brightness_min: float = 230.0
    glare_clipped_ratio_min: float = 0.05
    low_contrast_std_max: float = 22.0


def assess_image_quality(
    image_path: Path,
    image_id: str,
    derived_dir: Path | None = None,
    thresholds: QualityThresholds = QualityThresholds(),
) -> ImageQualityReport:
    """Evaluate resolution, blur, brightness, and contrast without altering original evidence."""
    img_bgr = cv2.imread(str(image_path))
    if img_bgr is None:
        return ImageQualityReport(
            image_id=image_id,
            width=0,
            height=0,
            blur_laplacian_var=0.0,
            is_blurry=True,
            mean_brightness=0.0,
            is_too_dark=True,
            is_overexposed=False,
            contrast_std=0.0,
            overall_quality="poor",
            limitations=["Could not decode image for quality assessment."],
            suggested_actions=["Re-upload a valid JPEG, PNG, or WebP photograph."],
        )

    height, width = img_bgr.shape[:2]
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)

    lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    mean_brightness = float(np.mean(gray))
    contrast_std = float(np.std(gray))
    clipped_ratio = float(np.mean(gray >= 250))

    # Scale blur threshold gently for low-res thumbnails to avoid false positives
    res_factor = min(1.0, (width * height) / float(640 * 480))
    effective_blur_min = thresholds.blur_laplacian_var_min * max(0.45, res_factor)

    is_blurry = lap_var < effective_blur_min
    is_too_dark = mean_brightness < thresholds.dark_brightness_max
    is_overexposed = (
        mean_brightness > thresholds.overexposed_brightness_min
        or clipped_ratio >= thresholds.glare_clipped_ratio_min
    )
    low_res = width < thresholds.min_width or height < thresholds.min_height
    low_contrast = contrast_std < thresholds.low_contrast_std_max

    limitations: list[str] = []
    actions: list[str] = []

    if low_res:
        limitations.append(f"Low resolution ({width}x{height}).")
        actions.append("Move closer to the equipment nameplate or capture at higher camera resolution.")
    if is_blurry:
        limitations.append(f"Potential motion/focus blur (Laplacian variance={lap_var:.1f}).")
        actions.append("Hold the camera steady and refocus on the equipment nameplate.")
    if is_too_dark:
        limitations.append(f"Low illumination (mean brightness={mean_brightness:.1f}/255).")
        actions.append("Photograph the equipment label in better lighting or use a flashlight.")
    if is_overexposed:
        if mean_brightness > thresholds.overexposed_brightness_min:
            limitations.append(f"Overexposed highlights (mean brightness={mean_brightness:.1f}/255).")
        else:
            limitations.append(
                f"Localized glare / clipped highlights ({clipped_ratio * 100:.1f}% pixels >= 250)."
            )
        actions.append("Avoid reflections or glare on metallic nameplates by angling the camera slightly.")
    if low_contrast and not is_too_dark and not is_overexposed:
        limitations.append(f"Low contrast (std={contrast_std:.1f}).")
        actions.append("Capture another evidence angle with even lighting across the nameplate.")

    # Create a non-generative contrast-enhanced derived image if lighting/contrast is degraded
    derived_rel: str | None = None
    if derived_dir is not None and (is_too_dark or low_contrast):
        derived_dir.mkdir(parents=True, exist_ok=True)
        pil_img = Image.open(image_path).convert("RGB")
        if is_too_dark:
            pil_img = ImageEnhance.Brightness(pil_img).enhance(1.75)
        pil_img = ImageEnhance.Contrast(pil_img).enhance(1.5)
        out_path = derived_dir / f"{image_id}_enhanced.png"
        pil_img.save(out_path, format="PNG")
        derived_rel = out_path.name

    issue_count = sum([is_blurry, is_too_dark, is_overexposed, low_res, low_contrast])
    overall = "good" if issue_count == 0 else ("fair" if issue_count <= 2 else "poor")

    return ImageQualityReport(
        image_id=image_id,
        width=width,
        height=height,
        blur_laplacian_var=round(lap_var, 2),
        is_blurry=is_blurry,
        mean_brightness=round(mean_brightness, 2),
        is_too_dark=is_too_dark,
        is_overexposed=is_overexposed,
        contrast_std=round(contrast_std, 2),
        overall_quality=overall,
        limitations=limitations,
        suggested_actions=actions,
        derived_enhanced_path=derived_rel,
    )
