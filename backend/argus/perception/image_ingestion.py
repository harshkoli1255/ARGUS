"""Secure physical evidence image ingestion, validation, EXIF normalization, and metadata stripping."""

import hashlib
import io
import uuid
from datetime import UTC, datetime
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from argus.schemas.inspection import IngestedImageRecord

SUPPORTED_FORMATS: dict[str, tuple[str, str]] = {
    "JPEG": ("image/jpeg", ".jpg"),
    "PNG": ("image/png", ".png"),
    "WEBP": ("image/webp", ".webp"),
}


class ImageIngestionError(ValueError):
    """Raised when an uploaded image fails security, size, or format validation."""


class ImageIngestionService:
    """Validates, sanitizes, hashes, and stores uploaded site photographs."""

    def __init__(
        self,
        storage_root: Path,
        max_upload_bytes: int = 10 * 1024 * 1024,
        max_image_pixels: int = 25_000_000,
    ) -> None:
        self._root = Path(storage_root).resolve()
        self._root.mkdir(parents=True, exist_ok=True)
        self._max_upload_bytes = max_upload_bytes
        self._max_image_pixels = max_image_pixels

    @property
    def storage_root(self) -> Path:
        """Return the resolved evidence storage root."""
        return self._root

    def resolve_safe_path(self, relative_path: str) -> Path:
        """Resolve a stored evidence path strictly within storage_root."""
        candidate = (self._root / relative_path).resolve()
        if not candidate.is_relative_to(self._root):
            raise ImageIngestionError(f"Unsafe evidence path '{relative_path}'.")
        return candidate

    def ingest_bytes(
        self,
        raw_bytes: bytes,
        project_id: str,
        observation_id: str,
        captured_at: datetime | None = None,
        user_reported_at: datetime | None = None,
        existing_hash_image_id: str | None = None,
    ) -> IngestedImageRecord:
        """Validate raw image bytes, strip EXIF/GPS metadata, and persist a sanitized copy."""
        if not raw_bytes:
            raise ImageIngestionError("Uploaded image payload is empty.")
        if len(raw_bytes) > self._max_upload_bytes:
            raise ImageIngestionError(
                f"Upload exceeds maximum allowed size ({len(raw_bytes)} > {self._max_upload_bytes} bytes)."
            )

        # Configure Pillow decompression-bomb limit safely per call
        Image.MAX_IMAGE_PIXELS = self._max_image_pixels
        try:
            with Image.open(io.BytesIO(raw_bytes)) as img:
                img_format = (img.format or "").upper()
                if img_format not in SUPPORTED_FORMATS:
                    raise ImageIngestionError(
                        f"Unsupported image format '{img_format or 'unknown'}'. Allowed: JPEG, PNG, WebP."
                    )
                img.verify()
        except Image.DecompressionBombError as exc:
            raise ImageIngestionError("Image rejected: exceeds safe pixel/decompression limit.") from exc
        except (UnidentifiedImageError, OSError) as exc:
            raise ImageIngestionError(f"Malformed or unreadable image file: {exc}") from exc

        # Re-open after verify() to apply EXIF orientation and strip all metadata
        with Image.open(io.BytesIO(raw_bytes)) as img:
            exif_data = img.getexif()
            has_orientation = bool(exif_data and exif_data.get(274, 1) != 1)
            oriented = ImageOps.exif_transpose(img)
            if oriented.mode not in ("RGB", "RGBA"):
                oriented = oriented.convert("RGB")
            elif img_format == "JPEG" and oriented.mode == "RGBA":
                oriented = oriented.convert("RGB")

            width, height = oriented.size
            if width * height > self._max_image_pixels:
                raise ImageIngestionError("Image dimensions exceed maximum allowed pixel count.")

            mime_type, ext = SUPPORTED_FORMATS[img_format]
            clean_buf = io.BytesIO()
            save_kwargs = {"format": img_format}
            if img_format == "JPEG":
                save_kwargs["quality"] = 92
            oriented.save(clean_buf, **save_kwargs)
            sanitized_bytes = clean_buf.getvalue()

        content_hash = f"sha256:{hashlib.sha256(sanitized_bytes).hexdigest()}"
        image_id = f"IMG-{uuid.uuid4().hex[:12].upper()}"
        safe_proj = "".join(c for c in project_id if c.isalnum() or c in ("-", "_"))
        rel_path = f"{safe_proj}/{observation_id}/{image_id}{ext}"
        target_path = self.resolve_safe_path(rel_path)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_bytes(sanitized_bytes)

        return IngestedImageRecord(
            image_id=image_id,
            project_id=project_id,
            observation_id=observation_id,
            relative_path=rel_path,
            derived_paths=[],
            mime_type=mime_type,
            width=width,
            height=height,
            byte_size=len(sanitized_bytes),
            content_hash=content_hash,
            exif_orientation_applied=has_orientation,
            metadata_stripped=True,
            captured_at=captured_at,
            user_reported_at=user_reported_at,
            server_received_at=datetime.now(UTC),
            duplicate_of_image_id=existing_hash_image_id,
        )
