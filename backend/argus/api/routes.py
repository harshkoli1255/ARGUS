"""HTTP API routes for health, readiness, project context, perception, and floor plans."""

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field

from argus import __version__
from argus.core.database import check_db_ready
from argus.evidence.registry import UnsafePathError
from argus.perception.image_ingestion import ImageIngestionError
from argus.perception.ocr_provider import is_tesseract_available
from argus.providers.base import ProjectNotFoundError
from argus.schemas.inspection import InspectionIntent, InspectionRequest
from argus.services.inspection_service import InspectionNotFoundError
from argus.services.investigation_service import AgentRunNotFoundError
from argus.services.observation_service import ObservationNotFoundError
from argus.services.review_service import ReviewStatus
from argus.workflows.agent_state import ExecutionBudget, InvalidStateTransitionError

router = APIRouter()


@router.get("/health")
def health() -> dict:
    """Liveness probe reporting service identity and timestamp."""
    return {
        "status": "ok",
        "service": "argus-backend",
        "version": __version__,
        "timestamp": datetime.now(UTC).isoformat(),
    }


@router.get("/ready")
def readiness(request: Request) -> dict:
    """Readiness probe reporting honest DB, OCR, QR, Gemini, and MCP status."""
    engine = request.app.state.db_engine
    context_service = request.app.state.context_service
    model_provider = request.app.state.model_provider

    db_ok = check_db_ready(engine)
    projects = context_service.list_projects()
    model_status = model_provider.status()
    ocr_ok = is_tesseract_available()

    overall = "ready" if (db_ok and len(projects) > 0) else "degraded"
    return {
        "status": overall,
        "database": {"connected": db_ok, "dialect": engine.dialect.name},
        "context_provider": {
            "name": context_service.provider_name,
            "projects_loaded": len(projects),
        },
        "perception_capabilities": {
            "local_ocr": {"available": ocr_ok, "provider": "tesseract"},
            "qr_decoder": {"available": True, "provider": "opencv_qr"},
            "degraded_local_mode": not model_status.configured,
        },
        "model_provider": {
            **model_status.model_dump(),
            "live_tested": False,
        },
        "mcp_server": {
            "module": "argus.mcp.server",
            "transport": request.app.state.settings.mcp_transport,
            "implemented_tools": [
                "get_project_context",
                "get_equipment_context",
                "get_location_context",
                "get_document_revision_history",
                "get_evidence",
                "get_schedule_dependencies",
                "analyze_physical_observation",
                "get_observation_status",
                "provide_additional_observation",
                "get_observation_evidence",
                "verify_installation",
                "get_inspection_status",
                "provide_inspection_evidence",
                "analyze_schedule_impact",
                "evaluate_counterfactual",
                "start_investigation",
                "resume_investigation",
                "get_investigation_status",
                "get_investigation_trace",
                "get_asset_history",
            ],
        },
    }


@router.get("/api/v1/manifest")
def get_dataset_manifest(request: Request) -> dict:
    """Return the generated DATASET_MANIFEST.json if present."""
    data_dir = Path(request.app.state.settings.project_data_dir)
    candidates = [data_dir.parent / "DATASET_MANIFEST.json", data_dir / "DATASET_MANIFEST.json"]
    for cand in candidates:
        if cand.is_file():
            return json.loads(cand.read_text(encoding="utf-8"))
    raise HTTPException(status_code=404, detail="DATASET_MANIFEST.json not found.")


@router.get("/api/v1/projects")
def list_projects(request: Request) -> dict:
    """List projects available from the configured ProjectContextProvider."""
    context_service = request.app.state.context_service
    projects = context_service.list_projects()
    return {
        "provider": context_service.provider_name,
        "projects": [p.model_dump(mode="json") for p in projects],
    }


@router.get("/api/v1/projects/{project_id}/context")
def get_project_context(
    project_id: str,
    request: Request,
    asset_tag: str | None = Query(default=None),
    location_code: str | None = Query(default=None),
) -> dict:
    """Retrieve grounded project context using the shared ProjectContextService."""
    context_service = request.app.state.context_service
    try:
        bundle = context_service.get_context(
            project_id=project_id,
            asset_tag=asset_tag,
            location_code=location_code,
        )
    except ProjectNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return {
        "provider": context_service.provider_name,
        "context": bundle.model_dump(mode="json"),
    }


@router.post("/api/v1/projects/{project_id}/observations")
async def create_observation(
    project_id: str,
    request: Request,
    files: Annotated[list[UploadFile], File()],
    location_marker: Annotated[str | None, Form()] = None,
    asset_tag_hint: Annotated[str | None, Form()] = None,
    notes: Annotated[str | None, Form()] = None,
) -> dict:
    """Ingest one or more site photographs and execute the Phase 2 perception pipeline."""
    obs_service = request.app.state.observation_service
    payloads = [await f.read() for f in files]
    try:
        result = obs_service.create_observation(
            project_id=project_id,
            image_payloads=payloads,
            location_marker=location_marker,
            asset_tag_hint=asset_tag_hint,
            notes=notes,
        )
        return result.model_dump(mode="json")
    except ProjectNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ImageIngestionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/api/v1/projects/{project_id}/observations")
def list_observations(project_id: str, request: Request) -> dict:
    """List persisted physical observations for a project."""
    obs_service = request.app.state.observation_service
    try:
        items = obs_service.list_observations(project_id)
        return {
            "project_id": project_id,
            "count": len(items),
            "observations": [o.model_dump(mode="json") for o in items],
        }
    except ProjectNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/api/v1/projects/{project_id}/observations/{observation_id}/images/{image_id}")
def get_sanitized_observation_image(
    project_id: str, observation_id: str, image_id: str, request: Request
) -> Response:
    """Serve a sanitized observation image safely within project scope."""
    obs_service = request.app.state.observation_service
    try:
        data, mime = obs_service.read_sanitized_image(project_id, observation_id, image_id)
        return Response(content=data, media_type=mime)
    except (ProjectNotFoundError, ObservationNotFoundError, FileNotFoundError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ImageIngestionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/api/v1/projects/{project_id}/fixture-observations")
def list_fixture_observations(project_id: str, request: Request) -> dict:
    """List synthetic observation fixture filenames for guided demo uploads."""
    ctx_service = request.app.state.context_service
    try:
        proj_dir = ctx_service._provider.get_project_dir(project_id)  # type: ignore[attr-defined]
        obs_dir = proj_dir / "observations"
        files = sorted(p.name for p in obs_dir.glob("obs_*.png")) if obs_dir.is_dir() else []
        return {"project_id": project_id, "is_synthetic": True, "fixtures": files}
    except ProjectNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/api/v1/projects/{project_id}/fixture-observations/{filename}")
def get_fixture_observation_image(project_id: str, filename: str, request: Request) -> Response:
    """Safely serve a synthetic fixture observation PNG for guided demonstration."""
    ctx_service = request.app.state.context_service
    try:
        proj_dir = ctx_service._provider.get_project_dir(project_id).resolve()  # type: ignore[attr-defined]
        obs_dir = (proj_dir / "observations").resolve()
        candidate = (obs_dir / filename).resolve()
        if not candidate.is_relative_to(obs_dir) or candidate.suffix.lower() != ".png":
            raise HTTPException(status_code=400, detail="Unsafe fixture path.")
        if not candidate.is_file():
            raise HTTPException(status_code=404, detail="Fixture image not found.")
        return Response(content=candidate.read_bytes(), media_type="image/png")
    except ProjectNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/api/v1/projects/{project_id}/observations/{observation_id}")
def get_observation(project_id: str, observation_id: str, request: Request) -> dict:
    """Retrieve a persisted project-scoped physical observation."""
    obs_service = request.app.state.observation_service
    try:
        return obs_service.get_observation(project_id, observation_id).model_dump(mode="json")
    except (ProjectNotFoundError, ObservationNotFoundError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/api/v1/projects/{project_id}/observations/{observation_id}/evidence")
async def add_observation_evidence(
    project_id: str,
    observation_id: str,
    request: Request,
    files: Annotated[list[UploadFile], File()],
    location_marker: Annotated[str | None, Form()] = None,
    notes: Annotated[str | None, Form()] = None,
) -> dict:
    """Supplement an existing persisted observation with additional photographs."""
    obs_service = request.app.state.observation_service
    payloads = [await f.read() for f in files]
    try:
        result = obs_service.add_evidence(
            project_id=project_id,
            observation_id=observation_id,
            image_payloads=payloads,
            location_marker=location_marker,
            notes=notes,
        )
        return result.model_dump(mode="json")
    except (ProjectNotFoundError, ObservationNotFoundError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ImageIngestionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/api/v1/projects/{project_id}/observations/{observation_id}/evidence")
def get_observation_evidence(project_id: str, observation_id: str, request: Request) -> dict:
    """List sanitized image evidence records for a project-scoped observation."""
    obs_service = request.app.state.observation_service
    try:
        items = obs_service.get_observation_evidence(project_id, observation_id)
        return {
            "project_id": project_id,
            "observation_id": observation_id,
            "count": len(items),
            "evidence": [i.model_dump(mode="json") for i in items],
        }
    except (ProjectNotFoundError, ObservationNotFoundError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


class _SupplementInspectionBody(BaseModel):
    observation_ids: list[str] = Field(default_factory=list)
    location_marker: str | None = None


class _CounterfactualBody(BaseModel):
    proposed_location_marker: str | None = None
    proposed_asset_tag: str | None = None


@router.post("/api/v1/projects/{project_id}/inspections")
def create_inspection(project_id: str, body: InspectionRequest, request: Request) -> dict:
    """Run evidence-grounded contextual verification for observations in a project."""
    insp_service = request.app.state.inspection_service
    try:
        res = insp_service.create_inspection(
            project_id=project_id,
            observation_ids=body.observation_ids,
            intent=body.intent,
            asset_tag_hint=body.asset_tag_hint,
            location_marker=body.location_marker,
        )
        return res.model_dump(mode="json")
    except (ProjectNotFoundError, ObservationNotFoundError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/api/v1/projects/{project_id}/inspections")
def list_inspections(project_id: str, request: Request) -> dict:
    """List persisted inspections for a project."""
    insp_service = request.app.state.inspection_service
    try:
        items = insp_service.list_inspections(project_id)
        return {"project_id": project_id, "count": len(items), "inspections": [i.model_dump(mode="json") for i in items]}
    except ProjectNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/api/v1/projects/{project_id}/inspections/{inspection_id}")
def get_inspection_detail(project_id: str, inspection_id: str, request: Request) -> dict:
    """Retrieve a persisted project-scoped inspection result."""
    insp_service = request.app.state.inspection_service
    try:
        return insp_service.get_inspection(project_id, inspection_id).model_dump(mode="json")
    except (ProjectNotFoundError, InspectionNotFoundError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/api/v1/projects/{project_id}/inspections/{inspection_id}/evidence")
def add_inspection_evidence(
    project_id: str, inspection_id: str, body: _SupplementInspectionBody, request: Request
) -> dict:
    """Supplement an inspection with new observation IDs and re-evaluate."""
    insp_service = request.app.state.inspection_service
    try:
        return insp_service.add_evidence_and_reevaluate(
            project_id=project_id,
            inspection_id=inspection_id,
            observation_ids=body.observation_ids,
            location_marker=body.location_marker,
        ).model_dump(mode="json")
    except (ProjectNotFoundError, InspectionNotFoundError, ObservationNotFoundError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/api/v1/projects/{project_id}/inspections/{inspection_id}/reevaluate")
def reevaluate_inspection(project_id: str, inspection_id: str, request: Request) -> dict:
    """Re-run contextual verification on an existing inspection."""
    insp_service = request.app.state.inspection_service
    try:
        return insp_service.add_evidence_and_reevaluate(
            project_id=project_id, inspection_id=inspection_id
        ).model_dump(mode="json")
    except (ProjectNotFoundError, InspectionNotFoundError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/api/v1/projects/{project_id}/inspections/{inspection_id}/impact")
def get_inspection_impact(project_id: str, inspection_id: str, request: Request) -> dict:
    """Return downstream schedule impact analysis for an inspection."""
    insp_service = request.app.state.inspection_service
    try:
        res = insp_service.get_inspection(project_id, inspection_id)
        return {
            "project_id": project_id,
            "inspection_id": inspection_id,
            "schedule_impact": res.schedule_impact.model_dump(mode="json") if res.schedule_impact else None,
        }
    except (ProjectNotFoundError, InspectionNotFoundError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/api/v1/projects/{project_id}/inspections/{inspection_id}/counterfactual")
def run_inspection_counterfactual(
    project_id: str, inspection_id: str, body: _CounterfactualBody, request: Request
) -> dict:
    """Evaluate a hypothetical corrective action without mutating project state."""
    insp_service = request.app.state.inspection_service
    try:
        return insp_service.run_counterfactual(
            project_id=project_id,
            inspection_id=inspection_id,
            proposed_location_marker=body.proposed_location_marker,
            proposed_asset_tag=body.proposed_asset_tag,
        ).model_dump(mode="json")
    except (ProjectNotFoundError, InspectionNotFoundError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


class _StartAgentRunBody(BaseModel):
    intent: InspectionIntent = InspectionIntent.INSTALLATION_CHECK
    objective: str = "Pre-installation contextual verification"
    observation_ids: list[str] = Field(default_factory=list)
    location_marker: str | None = None
    asset_tag_hint: str | None = None
    budget: ExecutionBudget | None = None


class _ResumeAgentRunBody(BaseModel):
    observation_ids: list[str] = Field(default_factory=list)
    location_marker: str | None = None
    asset_tag_hint: str | None = None


class _ReviewStatusBody(BaseModel):
    status: ReviewStatus
    reason: str = ""


@router.post("/api/v1/projects/{project_id}/agent-runs")
def start_agent_run(project_id: str, body: _StartAgentRunBody, request: Request) -> dict:
    """Start a bounded, persistent adaptive agent investigation."""
    inv = request.app.state.investigation_service
    try:
        run = inv.start_investigation(
            project_id=project_id,
            intent=body.intent,
            objective=body.objective,
            observation_ids=body.observation_ids,
            location_marker=body.location_marker,
            asset_tag_hint=body.asset_tag_hint,
            budget=body.budget,
        )
        return run.model_dump(mode="json")
    except (ProjectNotFoundError, ObservationNotFoundError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/api/v1/projects/{project_id}/agent-runs")
def list_agent_runs(project_id: str, request: Request) -> dict:
    """List persisted adaptive agent runs for a project."""
    inv = request.app.state.investigation_service
    try:
        runs = inv.list_runs(project_id)
        return {"project_id": project_id, "count": len(runs), "agent_runs": [r.model_dump(mode="json") for r in runs]}
    except ProjectNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/api/v1/projects/{project_id}/agent-runs/{run_id}")
def get_agent_run(project_id: str, run_id: str, request: Request) -> dict:
    """Retrieve a persisted project-scoped agent run."""
    inv = request.app.state.investigation_service
    try:
        return inv.get_run(project_id, run_id).model_dump(mode="json")
    except (ProjectNotFoundError, AgentRunNotFoundError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/api/v1/projects/{project_id}/agent-runs/{run_id}/resume")
def resume_agent_run(project_id: str, run_id: str, body: _ResumeAgentRunBody, request: Request) -> dict:
    """Resume an existing agent run with new evidence."""
    inv = request.app.state.investigation_service
    try:
        return inv.resume_investigation(
            project_id=project_id,
            run_id=run_id,
            observation_ids=body.observation_ids,
            location_marker=body.location_marker,
            asset_tag_hint=body.asset_tag_hint,
        ).model_dump(mode="json")
    except (ProjectNotFoundError, AgentRunNotFoundError, ObservationNotFoundError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except InvalidStateTransitionError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/api/v1/projects/{project_id}/agent-runs/{run_id}/cancel")
def cancel_agent_run(project_id: str, run_id: str, request: Request) -> dict:
    """Cancel an active or paused agent run."""
    inv = request.app.state.investigation_service
    try:
        return inv.cancel_investigation(project_id, run_id).model_dump(mode="json")
    except (ProjectNotFoundError, AgentRunNotFoundError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except InvalidStateTransitionError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/api/v1/projects/{project_id}/agent-runs/{run_id}/trace")
def get_agent_run_trace(project_id: str, run_id: str, request: Request) -> dict:
    """Return the structured tool execution trace and budget consumption for an agent run."""
    inv = request.app.state.investigation_service
    try:
        run = inv.get_run(project_id, run_id)
        return {
            "project_id": project_id,
            "run_id": run_id,
            "state": run.state.value,
            "budget_used": run.budget_used.model_dump(mode="json"),
            "tool_history": [t.model_dump(mode="json") for t in run.tool_history],
        }
    except (ProjectNotFoundError, AgentRunNotFoundError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/api/v1/projects/{project_id}/equipment/{asset_id}/history")
def get_equipment_history(project_id: str, asset_id: str, request: Request) -> dict:
    """Retrieve contextual memory timeline for an equipment asset."""
    mem = request.app.state.memory_service
    try:
        return mem.get_asset_history(project_id, asset_id)
    except (ProjectNotFoundError, KeyError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/api/v1/projects/{project_id}/review-queue")
def list_review_queue(project_id: str, request: Request) -> dict:
    """List persistent human-in-the-loop review items for a project."""
    context_service = request.app.state.context_service
    rev_service = request.app.state.review_service
    try:
        context_service.get_context(project_id=project_id)
        items = rev_service.list_queue(project_id)
        return {"project_id": project_id, "count": len(items), "items": [i.model_dump(mode="json") for i in items]}
    except ProjectNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/api/v1/projects/{project_id}/review-queue/{review_id}/status")
def update_review_item(
    project_id: str, review_id: str, body: _ReviewStatusBody, request: Request
) -> dict:
    """Update a human-review queue item (requires documented reason for resolution)."""
    rev_service = request.app.state.review_service
    try:
        return rev_service.update_status(
            project_id=project_id,
            review_id=review_id,
            new_status=body.status,
            reason=body.reason,
        ).model_dump(mode="json")
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/api/v1/projects/{project_id}/equipment")
def list_project_equipment(project_id: str, request: Request) -> dict:
    """List all equipment assets for a project."""
    context_service = request.app.state.context_service
    try:
        bundle = context_service.get_context(project_id=project_id)
    except ProjectNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "project_id": project_id,
        "count": len(bundle.assets),
        "assets": [a.model_dump(mode="json") for a in bundle.assets],
    }


@router.get("/api/v1/projects/{project_id}/equipment/{asset_id}")
def get_equipment_detail(project_id: str, asset_id: str, request: Request) -> dict:
    """Return equipment asset details and graph context."""
    context_service = request.app.state.context_service
    try:
        return context_service.get_equipment(project_id, asset_id)
    except (ProjectNotFoundError, KeyError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/api/v1/projects/{project_id}/equipment/{asset_id}/graph")
def get_equipment_graph(project_id: str, asset_id: str, request: Request) -> dict:
    """Return the dynamic ConstructionEvidenceGraph neighborhood for an equipment asset."""
    context_service = request.app.state.context_service
    try:
        graph = context_service.get_graph(project_id)
        return {
            "summary": graph.summary(),
            "asset_graph": graph.get_asset_context(asset_id),
        }
    except (ProjectNotFoundError, KeyError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/api/v1/projects/{project_id}/locations")
def list_project_locations(project_id: str, request: Request) -> dict:
    """List installation zones and spatial hierarchy for a project."""
    context_service = request.app.state.context_service
    try:
        bundle = context_service.get_context(project_id=project_id)
    except ProjectNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "project_id": project_id,
        "count": len(bundle.locations),
        "locations": [loc.model_dump(mode="json") for loc in bundle.locations],
    }


@router.get("/api/v1/projects/{project_id}/locations/{location_id}")
def get_location_detail(project_id: str, location_id: str, request: Request) -> dict:
    """Return location details with planned and last-observed equipment."""
    context_service = request.app.state.context_service
    try:
        return context_service.get_location(project_id, location_id)
    except (ProjectNotFoundError, KeyError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/api/v1/projects/{project_id}/documents/{document_id}/revisions")
def get_document_revisions(project_id: str, document_id: str, request: Request) -> dict:
    """Return controlled document revision history."""
    context_service = request.app.state.context_service
    try:
        return context_service.get_document_revisions(project_id, document_id)
    except (ProjectNotFoundError, KeyError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/api/v1/projects/{project_id}/schedule/{activity_id}/dependencies")
def get_schedule_dependencies(project_id: str, activity_id: str, request: Request) -> dict:
    """Return upstream predecessors and downstream affected activities."""
    context_service = request.app.state.context_service
    try:
        return context_service.get_schedule_dependencies(project_id, activity_id)
    except (ProjectNotFoundError, KeyError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/api/v1/projects/{project_id}/evidence/{source_id}")
def get_evidence_reference(project_id: str, source_id: str, request: Request) -> dict:
    """Resolve an evidence source_id safely to its underlying document and hash."""
    context_service = request.app.state.context_service
    try:
        return context_service.resolve_evidence(project_id, source_id)
    except UnsafePathError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except (ProjectNotFoundError, KeyError, FileNotFoundError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/api/v1/projects/{project_id}/floorplans")
def list_floorplans(project_id: str, request: Request) -> dict:
    """List available logical SVG floor plans for a project."""
    context_service = request.app.state.context_service
    try:
        return {
            "project_id": project_id,
            "floorplans": context_service.list_floorplans(project_id),
        }
    except ProjectNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/api/v1/projects/{project_id}/floorplans/{filename}")
def get_floorplan_svg(project_id: str, filename: str, request: Request) -> Response:
    """Serve an SVG floor plan safely without path traversal."""
    context_service = request.app.state.context_service
    try:
        svg = context_service.read_floorplan_svg(project_id, filename)
        return Response(content=svg, media_type="image/svg+xml")
    except UnsafePathError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except (ProjectNotFoundError, FileNotFoundError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
