# Release Claims Register — ARGUS (`v1.0.0-rc.1`)

Every claim approved for the pitch deck and Devpost submission is mapped below to its exact code and verification artifact:

| Claim | Supporting Implementation | Supporting Verification Artifact | Sample / Limitation |
|---|---|---|---|
| **Hybrid Multimodal Perception** | `observation_service.py`, `gemini_provider.py` | `test_phase2_perception.py`, `phase6_benchmark_results.json` | Gemini `503` fallback verified; `n=6` image benchmark |
| **Evidence Fusion & EXIF Stripping** | `ingestion_validator.py`, fusion pipeline | `test_image_ingestion_validation_exif_and_metadata_strip` | Strips EXIF/GPS before storage/LLM |
| **Zero-False-Verification Reasoning** | `decision_engine.py` | `phase6_1_benchmark_results.json` | **`0` false verifs** across `n=118` tested runs (`A, B, C, C2, Gen-Reg`) |
| **Diagnostic & Generalization Accuracy** | `decision_engine.py`, `delivery_verifier.py` | `phase6_1_benchmark_results.json`, `test_phase6_gates.py` | `22/22` on diagnostic `C2`; `6/6` on dev-authored `Gen-Reg`; original `C` preserved (`4/22`) |
| **Adaptive Resumable Agent** | `investigation_service.py`, `agent_state.py` | `test_phase4_ten_demos_and_restart_recovery`, `smoke_test_agent.py` | Pause/resume verified across SQLite persistence |
| **20-Tool MCP Server** | `backend/argus/mcp/server.py` | `tests/integration/test_mcp_integration.py` | `stdio` MCP verified; direct Amber API awaiting access |
| **Evidence Registry Integrity** | `EvidenceRegistry` | `TRUST_AND_EVIDENCE_AUDIT.md` | `152/152` files resolved, `0` SHA-256 mismatches |
| **Docker & Responsive UI** | `docker-compose.yml`, `apps/web/` | `argus.spec.ts` (`2/2` Playwright), Docker restart check | Desktop (`1440×900`) & mobile (`375×812`, `390×844`) verified |
