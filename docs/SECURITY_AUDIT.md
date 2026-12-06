# Security & Privacy Audit (Phase 6)

## 1. Controls Verified
- **File Upload Validation & Decompression-Bomb Protection:** `backend/argus/services/ingestion_validator.py` validates magic bytes/MIME types, enforces size/pixel limits, and strips EXIF/GPS metadata before persistence or model calls.
- **Path Traversal Prevention:** `EvidenceRegistry` and `observation_service.py` resolve paths against canonical project/evidence root directories and reject traversal attempts.
- **SQL Injection Prevention:** All SQLite queries use parameterized SQLAlchemy ORM/Core statements (`0` raw string-interpolated SQL).
- **Frontend XSS Hardening:** During Phase 6 security review, replaced `dangerouslySetInnerHTML={{ __html: svgContent }}` in `apps/web/src/pages/SiteIntelligencePage.tsx` with sandboxed `<img src="data:image/svg+xml;charset=utf-8,..." />` rendering (`0` `dangerouslySetInnerHTML` sinks remain in `apps/web/src/`).
- **Secrets & Container Hygiene:** `.env` is gitignored (`0` `.env` files tracked in `git ls-files`) and excluded from Docker images (`/app` and `/app/backend` verified clean in container).
- **MCP Protocol Security:** `argus.mcp.server` enforces Pydantic-validated arguments, allowlisted tools (`AgentToolRegistry`), execution budgets, and project scoping.

## 2. Residual Risks & Limitations (Documented Honestly)
- **Authentication:** The current HTTP API is a local-first single-workspace hackathon demonstration without multi-tenant RBAC/OAuth authentication; do not expose mutation endpoints directly to the public internet without an auth proxy.
- **CORS:** Local development CORS origins should be tightened via `ARGUS_CORS_ORIGINS` before any remote deployment.
