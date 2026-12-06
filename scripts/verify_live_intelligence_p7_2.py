"""Phase 7.2 Live Image-Based Intelligence Verification (Scenarios A–O)."""

import io
import json
import sys
import tempfile
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import qrcode

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from argus.core.config import Settings
from argus.core.database import create_db_engine, init_db, make_session_factory
from argus.providers.local_provider import LocalProjectContextProvider
from argus.repositories.persistence import ProjectRepository
from argus.schemas.inspection import InspectionIntent
from argus.services.context_service import ProjectContextService
from argus.services.inspection_service import InspectionService
from argus.services.investigation_service import InvestigationService
from argus.services.observation_service import ObservationService
from argus.services.review_service import ReviewService


def _render_label(lines: list[str]) -> bytes:
    img = Image.new("RGB", (900, 420), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=28)
    y = 28
    for line in lines:
        draw.text((28, y), line, fill=(0, 0, 0), font=font)
        y += 52
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _render_qr(payload: str) -> bytes:
    img = qrcode.make(payload).convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    sample_dir = repo_root / "data" / "sample_projects"
    obs_dir = sample_dir / "project_apex" / "observations"

    with tempfile.TemporaryDirectory() as tmp:
        tp = Path(tmp)
        settings = Settings(
            ARGUS_DATABASE_URL=f"sqlite:///{tp / 'p72.db'}",
            ARGUS_EVIDENCE_STORAGE_DIR=tp / "ev",
            ARGUS_PROJECT_DATA_DIR=sample_dir,
            GEMINI_API_KEY="",
        )
        engine = create_db_engine(settings.database_url)
        init_db(engine)
        sf = make_session_factory(engine)
        ctx_svc = ProjectContextService(LocalProjectContextProvider(sample_dir))
        with sf() as s:
            for p in ctx_svc.list_projects():
                ProjectRepository(s).upsert(p)
        obs_svc = ObservationService(settings, sf, ctx_svc)
        insp_svc = InspectionService(sf, ctx_svc, obs_svc)
        rev_svc = ReviewService(sf)
        inv_svc = InvestigationService(sf, ctx_svc, obs_svc, insp_svc, rev_svc)

        # Look up exact synthetic fields from PROJECT-APEX & PROJECT-MERIDIAN (for test fixture generation only)
        apex = ctx_svc.get_context("PROJECT-APEX")
        mer = ctx_svc.get_context("PROJECT-MERIDIAN")
        ch401 = next(a for a in apex.assets if a.tag_number == "APEX-CH-401")
        ups104 = next(a for a in apex.assets if a.tag_number == "APEX-UPS-104")
        mer_a0 = mer.assets[0]

        scenarios = [
            ("A_correct_equipment_general", "PROJECT-APEX", InspectionIntent.GENERAL_OBSERVATION,
             [_render_label([f"TAG: {ch401.tag_number}", f"MODEL: {ch401.model_number}", f"SERIAL: {ch401.serial_number}"])],
             ch401.planned_location_id, "VERIFIED_AGAINST_RECORDS"),
            ("B_wrong_location", "PROJECT-APEX", InspectionIntent.INSTALLATION_CHECK,
             [(obs_dir / "obs_01_nameplate.png").read_bytes()], "LOC-F3-UPS", "MISMATCH_DETECTED"),
            ("C_wrong_voltage", "PROJECT-APEX", InspectionIntent.INSTALLATION_CHECK,
             [_render_label([f"TAG: {ch401.tag_number}", f"MODEL: {ch401.model_number}", "VOLTAGE: 208 V"])],
             ch401.planned_location_id, "MISMATCH_DETECTED"),
            ("D_unknown_asset", "PROJECT-APEX", InspectionIntent.INSTALLATION_CHECK,
             [_render_label(["TAG: UNKNOWN-XYZ-999", "MODEL: UNKNOWN-M1"])], "LOC-F4-PR-B", "NEEDS_MORE_EVIDENCE"),
            ("E_conflicting_qr_and_label", "PROJECT-APEX", InspectionIntent.INSTALLATION_CHECK,
             [_render_label([f"TAG: {ch401.tag_number}", f"MODEL: {ch401.model_number}"]),
              _render_qr(json.dumps({"project_id": "PROJECT-APEX", "tag_number": ups104.tag_number}))],
             ch401.planned_location_id, "HUMAN_REVIEW_REQUIRED"),
            ("F_blurred_nameplate", "PROJECT-APEX", InspectionIntent.INSTALLATION_CHECK,
             [(obs_dir / "obs_27_blurred.png").read_bytes()], "LOC-F4-PR-B", "NEEDS_MORE_EVIDENCE"),
            ("G_missing_location", "PROJECT-APEX", InspectionIntent.INSTALLATION_CHECK,
             [(obs_dir / "obs_01_nameplate.png").read_bytes()], None, "NEEDS_MORE_EVIDENCE"),
            ("H_simultaneous_model_and_location", "PROJECT-APEX", InspectionIntent.INSTALLATION_CHECK,
             [_render_label([f"TAG: {ch401.tag_number}", "MODEL: WRONG-CHILLER-999"])], "LOC-F1-RECV", "MISMATCH_DETECTED"),
            ("I_delivery_receiving_valid", "PROJECT-MERIDIAN", InspectionIntent.DELIVERY_RECEIVING,
             [_render_label([f"TAG: {mer_a0.tag_number}", f"MODEL: {mer_a0.model_number}", "QTY: 1"])],
             "MER-F1-RECV", "VERIFIED_AGAINST_RECORDS or NEEDS_MORE_EVIDENCE"),
            ("J_delivery_quantity_excess", "PROJECT-APEX", InspectionIntent.DELIVERY_RECEIVING,
             [_render_label([f"TAG: {ch401.tag_number}", f"MODEL: {ch401.model_number}", "QTY: 99"])],
             "LOC-F1-RECV", "MISMATCH_DETECTED"),
            ("K_delivery_missing_qty", "PROJECT-APEX", InspectionIntent.DELIVERY_RECEIVING,
             [_render_label([f"TAG: {ch401.tag_number}", f"MODEL: {ch401.model_number}"])],
             "LOC-F1-RECV", "NEEDS_MORE_EVIDENCE"),
            ("L_unapproved_doc_revision", "PROJECT-APEX", InspectionIntent.INSTALLATION_CHECK,
             [_render_label([f"TAG: {ups104.tag_number}", f"MODEL: {ups104.model_number}"])],
             ups104.planned_location_id, "HUMAN_REVIEW_REQUIRED"),
            ("M_missing_project_context_tag", "PROJECT-APEX", InspectionIntent.INSTALLATION_CHECK,
             [_render_label(["SERIAL: SN-ONLY-000"])], "LOC-F4-PR-B", "NEEDS_MORE_EVIDENCE"),
            ("O_project_meridian_general", "PROJECT-MERIDIAN", InspectionIntent.GENERAL_OBSERVATION,
             [_render_label([f"TAG: {mer_a0.tag_number}", f"MODEL: {mer_a0.model_number}"])],
             mer_a0.planned_location_id, "VERIFIED_AGAINST_RECORDS"),
        ]

        results = []
        for name, pid, intent, imgs, loc, exp in scenarios:
            t0 = time.perf_counter()
            run = inv_svc.start_investigation(
                project_id=pid,
                intent=intent,
                image_payloads=imgs,
                location_marker=loc,
            )
            lat = round((time.perf_counter() - t0) * 1000.0, 2)
            ir = run.inspection_result
            results.append({
                "case": name,
                "project_id": pid,
                "intent": intent.value,
                "expected": exp,
                "actual_state": run.state.value,
                "actual_verdict": ir.status.value if ir else None,
                "installation_approved": ir.installation_approved if ir else False,
                "matched_asset": ir.entity_resolution.matched_asset_id if ir and ir.entity_resolution else None,
                "findings": [f.finding_id for f in ir.findings] if ir else [],
                "evidence_refs": sum(len(f.evidence_refs) for f in ir.findings) if ir else 0,
                "tool_steps": len(run.tool_history),
                "latency_ms": lat,
            })

        # Scenario N: Adaptive pause & resume (G -> resume with location marker)
        t0 = time.perf_counter()
        run_n1 = inv_svc.start_investigation(
            project_id="PROJECT-APEX",
            intent=InspectionIntent.INSTALLATION_CHECK,
            image_payloads=[(obs_dir / "obs_01_nameplate.png").read_bytes()],
        )
        run_n2 = inv_svc.resume_investigation(
            project_id="PROJECT-APEX",
            run_id=run_n1.run_id,
            location_marker="LOC-F3-UPS",
        )
        lat_n = round((time.perf_counter() - t0) * 1000.0, 2)
        results.append({
            "case": "N_adaptive_pause_and_resume",
            "project_id": "PROJECT-APEX",
            "intent": "INSTALLATION_CHECK",
            "expected": "AWAITING_EVIDENCE -> COMPLETED (MISMATCH_DETECTED)",
            "initial_state": run_n1.state.value,
            "resumed_state": run_n2.state.value,
            "actual_verdict": run_n2.inspection_result.status.value if run_n2.inspection_result else None,
            "findings": [f.finding_id for f in run_n2.inspection_result.findings] if run_n2.inspection_result else [],
            "tool_steps": len(run_n2.tool_history),
            "latency_ms": lat_n,
        })
        engine.dispose()

    out_p = repo_root / "data" / "evaluation" / "artifacts" / "phase7_2_live_intelligence.json"
    out_p.write_text(json.dumps({"provider_mode": "local_ocr_qr_deterministic", "cases": results}, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
