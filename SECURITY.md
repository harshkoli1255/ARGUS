# Security & Privacy Policy — ARGUS

## 1. Implemented Safeguards
- **Secure Image Ingestion:** Validates magic bytes and MIME types (`PNG`, `JPEG`, `WebP`), enforces file-size (`10 MB`) and pixel/decompression-bomb limits, and strips EXIF/GPS metadata prior to storage or model calls (`backend/argus/services/ingestion_validator.py`).
- **Project-Scoped Access & Path Traversal Guards:** `EvidenceRegistry` and `observation_service.py` canonicalize paths within project/evidence roots (`152/152` registry entries verified).
- **Untrusted Input & Prompt-Injection Defense:** All OCR text, document excerpts, QR payloads, and LLM outputs are treated strictly as untrusted data, validated against Pydantic schemas, and cannot override deterministic safety gates (`test_phase6_adversarial.py`).
- **Frontend XSS Hardening:** Zero `dangerouslySetInnerHTML` sinks (`SiteIntelligencePage.tsx` renders SVGs via sandboxed `<img src="data:image/svg+xml;..." />`).
- **SQL & Secret Hygiene:** Parameterized SQLAlchemy queries; `.env` is gitignored and excluded from Docker images via `.dockerignore`.

## 2. Scope & Authentication Disclosure
- ARGUS provides **records-based verification** (`VERIFIED_AGAINST_RECORDS`, `installation_approved=False`), **not** engineering sign-off, and does not replace qualified construction professionals.
- Current HTTP/MCP interfaces are designed for **local-first / access-restricted demonstration** without multi-tenant OAuth/RBAC authentication; do not expose mutation endpoints directly to the public internet without an authenticating proxy.
