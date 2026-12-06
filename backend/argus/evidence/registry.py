"""Safe evidence file resolution, hash verification, and PyMuPDF text extraction."""

import csv
import hashlib
from pathlib import Path
from typing import Any

import pymupdf

from argus.schemas.domain import EvidenceRegistryEntry


class UnsafePathError(ValueError):
    """Raised when a relative path attempts directory traversal outside project root."""


class EvidenceRegistry:
    """Resolves EvidenceRegistryEntry citations to real files with path-traversal protection."""

    def __init__(self, project_root: Path, entries: list[EvidenceRegistryEntry]) -> None:
        self._root = project_root.resolve()
        self._entries = {entry.source_id: entry for entry in entries}

    def list_entries(self) -> list[EvidenceRegistryEntry]:
        """Return all registered evidence entries."""
        return list(self._entries.values())

    def get_entry(self, source_id: str) -> EvidenceRegistryEntry | None:
        """Return a registry entry by source_id."""
        return self._entries.get(source_id)

    def resolve_safe_path(self, relative_path: str) -> Path:
        """Resolve a relative path strictly inside the project root."""
        candidate = (self._root / relative_path).resolve()
        if not candidate.is_relative_to(self._root):
            raise UnsafePathError(
                f"Path '{relative_path}' escapes project root '{self._root}'."
            )
        return candidate

    @staticmethod
    def compute_sha256(path: Path) -> str:
        """Compute SHA-256 digest for a file."""
        h = hashlib.sha256()
        with path.open("rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return f"sha256:{h.hexdigest()}"

    @staticmethod
    def extract_pdf_page_text(path: Path, page_number: int) -> str:
        """Extract text from a 1-indexed PDF page using PyMuPDF."""
        doc = pymupdf.open(path)
        try:
            if page_number < 1 or page_number > len(doc):
                raise IndexError(
                    f"Page {page_number} out of range for '{path.name}' ({len(doc)} pages)."
                )
            return doc[page_number - 1].get_text("text")
        finally:
            doc.close()

    def resolve_evidence(self, source_id: str) -> dict[str, Any]:
        """Resolve an evidence entry to its underlying file, verify hash, and extract snippet."""
        entry = self._entries.get(source_id)
        if entry is None:
            raise KeyError(f"Evidence source '{source_id}' not found in registry.")

        resolved = self.resolve_safe_path(entry.relative_path)
        if not resolved.is_file():
            raise FileNotFoundError(f"Evidence file missing: {entry.relative_path}")

        actual_hash = self.compute_sha256(resolved)
        hash_matches = actual_hash == entry.content_hash
        extracted_text: str | None = None
        excerpt_verified = False

        suffix = resolved.suffix.lower()
        if suffix == ".pdf" and entry.page_number is not None:
            extracted_text = self.extract_pdf_page_text(resolved, entry.page_number)
            excerpt_verified = entry.excerpt.strip() in extracted_text
        elif suffix == ".csv":
            with resolved.open("r", encoding="utf-8", newline="") as f:
                rows = list(csv.DictReader(f))
            matched_rows = [
                r for r in rows if entry.record_key and any(v in entry.record_key for v in r.values() if v)
            ]
            if matched_rows:
                extracted_text = str(matched_rows[0])
                excerpt_verified = True
        elif suffix in {".svg", ".json", ".txt"}:
            content = resolved.read_text(encoding="utf-8")
            extracted_text = content[:500]
            excerpt_verified = entry.excerpt.strip() in content

        return {
            "source_id": entry.source_id,
            "document_id": entry.document_id,
            "document_type": entry.document_type,
            "relative_path": entry.relative_path,
            "page_number": entry.page_number,
            "record_key": entry.record_key,
            "document_revision": entry.document_revision,
            "classification": entry.classification,
            "canonical_excerpt": entry.excerpt,
            "extracted_source_preview": extracted_text[:400] if extracted_text else None,
            "excerpt_verified_in_file": excerpt_verified,
            "hash_verified": hash_matches,
            "actual_hash": actual_hash,
            "provenance_mode": "extracted_from_source_file",
        }
