"""ARGUS MCP Server built on the official MCP Python SDK."""

import base64
import binascii
from functools import lru_cache

from mcp.server.fastmcp import FastMCP

from argus.core.config import get_settings
from argus.core.database import create_db_engine, init_db, make_session_factory
from argus.evidence.registry import UnsafePathError
from argus.perception.image_ingestion import ImageIngestionError
from argus.providers.base import ProjectNotFoundError
from argus.providers.local_provider import LocalProjectContextProvider
from argus.repositories.persistence import ProjectRepository
from argus.schemas.inspection import InspectionIntent
from argus.services.context_service import ProjectContextService
from argus.services.contextual_memory_service import ContextualMemoryService
from argus.services.inspection_service import InspectionNotFoundError, InspectionService
from argus.services.investigation_service import AgentRunNotFoundError, InvestigationService
from argus.services.observation_service import ObservationNotFoundError, ObservationService
from argus.services.review_service import ReviewService
from argus.workflows.agent_state import InvalidStateTransitionError


@lru_cache
def get_context_service() -> ProjectContextService:
    """Construct and cache the shared ProjectContextService from runtime settings."""
    settings = get_settings()
    provider = LocalProjectContextProvider(settings.project_data_dir)
    return ProjectContextService(provider=provider)


@lru_cache
def get_observation_service() -> ObservationService:
    """Construct and cache the shared ObservationService from runtime settings."""
    settings = get_settings()
    engine = create_db_engine(settings.database_url)
    init_db(engine)
    session_factory = make_session_factory(engine)
    ctx_service = get_context_service()
    with session_factory() as session:
        repo = ProjectRepository(session)
        for project in ctx_service.list_projects():
            repo.upsert(project)
    return ObservationService(
        settings=settings,
        session_factory=session_factory,
        context_service=ctx_service,
    )


@lru_cache
def get_inspection_service() -> InspectionService:
    """Construct and cache the shared InspectionService from runtime settings."""
    settings = get_settings()
    engine = create_db_engine(settings.database_url)
    init_db(engine)
    session_factory = make_session_factory(engine)
    return InspectionService(
        session_factory=session_factory,
        context_service=get_context_service(),
        observation_service=get_observation_service(),
    )


@lru_cache
def get_investigation_service() -> InvestigationService:
    """Construct and cache the shared InvestigationService."""
    settings = get_settings()
    engine = create_db_engine(settings.database_url)
    init_db(engine)
    session_factory = make_session_factory(engine)
    return InvestigationService(
        session_factory=session_factory,
        context_service=get_context_service(),
        observation_service=get_observation_service(),
        inspection_service=get_inspection_service(),
        review_service=ReviewService(session_factory=session_factory),
    )


@lru_cache
def get_memory_service() -> ContextualMemoryService:
    """Construct and cache ContextualMemoryService."""
    settings = get_settings()
    engine = create_db_engine(settings.database_url)
    init_db(engine)
    return ContextualMemoryService(
        session_factory=make_session_factory(engine),
        context_service=get_context_service(),
    )


mcp = FastMCP(
    "argus-contextual-intelligence",
    instructions=(
        "ARGUS Contextual Intelligence MCP Server. Provides grounded construction project "
        "context, evidence graph, spatial locations, document revisions, schedule dependencies, "
        "evidence resolution, and multimodal physical observation analysis."
    ),
)


@mcp.tool()
def get_project_context(
    project_id: str,
    asset_tag: str | None = None,
    location_code: str | None = None,
) -> dict:
    """Retrieve construction project context (assets, POs, specs, locations, schedule, docs)."""
    service = get_context_service()
    try:
        bundle = service.get_context(
            project_id=project_id,
            asset_tag=asset_tag,
            location_code=location_code,
        )
        return {
            "status": "ok",
            "provider": service.provider_name,
            "context": bundle.model_dump(mode="json"),
        }
    except ProjectNotFoundError as exc:
        return {"status": "error", "error_code": "PROJECT_NOT_FOUND", "message": str(exc)}


@mcp.tool()
def get_equipment_context(project_id: str, asset_id_or_tag: str) -> dict:
    """Retrieve equipment asset details and its dynamic ConstructionEvidenceGraph context."""
    service = get_context_service()
    try:
        return {"status": "ok", **service.get_equipment(project_id, asset_id_or_tag)}
    except (ProjectNotFoundError, KeyError) as exc:
        return {"status": "error", "error_code": "NOT_FOUND", "message": str(exc)}


@mcp.tool()
def get_location_context(project_id: str, location_id_or_marker: str) -> dict:
    """Retrieve spatial location details with planned vs. last-observed equipment."""
    service = get_context_service()
    try:
        return {"status": "ok", **service.get_location(project_id, location_id_or_marker)}
    except (ProjectNotFoundError, KeyError) as exc:
        return {"status": "error", "error_code": "NOT_FOUND", "message": str(exc)}


@mcp.tool()
def get_document_revision_history(project_id: str, document_id: str) -> dict:
    """Retrieve controlled document revision history and superseded status."""
    service = get_context_service()
    try:
        return {"status": "ok", "document": service.get_document_revisions(project_id, document_id)}
    except (ProjectNotFoundError, KeyError) as exc:
        return {"status": "error", "error_code": "NOT_FOUND", "message": str(exc)}


@mcp.tool()
def get_evidence(project_id: str, source_id: str) -> dict:
    """Resolve an evidence source_id safely to its underlying document, excerpt, and SHA-256 hash."""
    service = get_context_service()
    try:
        return {"status": "ok", "evidence": service.resolve_evidence(project_id, source_id)}
    except UnsafePathError as exc:
        return {"status": "error", "error_code": "UNSAFE_PATH", "message": str(exc)}
    except (ProjectNotFoundError, KeyError, FileNotFoundError) as exc:
        return {"status": "error", "error_code": "NOT_FOUND", "message": str(exc)}


@mcp.tool()
def get_schedule_dependencies(project_id: str, activity_id: str) -> dict:
    """Retrieve upstream predecessors and downstream affected activities for a schedule task."""
    service = get_context_service()
    try:
        return {"status": "ok", **service.get_schedule_dependencies(project_id, activity_id)}
    except (ProjectNotFoundError, KeyError) as exc:
        return {"status": "error", "error_code": "NOT_FOUND", "message": str(exc)}


def _decode_base64_images(images_base64: list[str]) -> list[bytes]:
    """Safely decode base64 image payloads without touching arbitrary local paths or URLs."""
    if not images_base64:
        raise ImageIngestionError("At least one base64-encoded image is required.")
    payloads: list[bytes] = []
    for item in images_base64:
        try:
            payloads.append(base64.b64decode(item, validate=True))
        except (binascii.Error, ValueError) as exc:
            raise ImageIngestionError(f"Invalid base64 image payload: {exc}") from exc
    return payloads


@mcp.tool()
def analyze_physical_observation(
    project_id: str,
    images_base64: list[str],
    location_marker: str | None = None,
    asset_tag_hint: str | None = None,
    notes: str | None = None,
) -> dict:
    """Analyze base64-encoded site photograph(s) through the ARGUS perception pipeline."""
    service = get_observation_service()
    try:
        payloads = _decode_base64_images(images_base64)
        res = service.create_observation(
            project_id=project_id,
            image_payloads=payloads,
            location_marker=location_marker,
            asset_tag_hint=asset_tag_hint,
            notes=notes,
        )
        return {"status": "ok", "observation": res.model_dump(mode="json")}
    except ProjectNotFoundError as exc:
        return {"status": "error", "error_code": "PROJECT_NOT_FOUND", "message": str(exc)}
    except ImageIngestionError as exc:
        return {"status": "error", "error_code": "INVALID_IMAGE", "message": str(exc)}


@mcp.tool()
def get_observation_status(project_id: str, observation_id: str) -> dict:
    """Retrieve persisted perception status, fused attributes, conflicts, and evidence requests."""
    service = get_observation_service()
    try:
        res = service.get_observation(project_id, observation_id)
        return {"status": "ok", "observation": res.model_dump(mode="json")}
    except (ProjectNotFoundError, ObservationNotFoundError) as exc:
        return {"status": "error", "error_code": "NOT_FOUND", "message": str(exc)}


@mcp.tool()
def provide_additional_observation(
    project_id: str,
    observation_id: str,
    images_base64: list[str],
    location_marker: str | None = None,
    notes: str | None = None,
) -> dict:
    """Supplement an existing persisted observation with additional base64-encoded photographs."""
    service = get_observation_service()
    try:
        payloads = _decode_base64_images(images_base64)
        res = service.add_evidence(
            project_id=project_id,
            observation_id=observation_id,
            image_payloads=payloads,
            location_marker=location_marker,
            notes=notes,
        )
        return {"status": "ok", "observation": res.model_dump(mode="json")}
    except (ProjectNotFoundError, ObservationNotFoundError) as exc:
        return {"status": "error", "error_code": "NOT_FOUND", "message": str(exc)}
    except ImageIngestionError as exc:
        return {"status": "error", "error_code": "INVALID_IMAGE", "message": str(exc)}


@mcp.tool()
def get_observation_evidence(project_id: str, observation_id: str) -> dict:
    """Retrieve sanitized image evidence metadata and SHA-256 hashes for an observation."""
    service = get_observation_service()
    try:
        items = service.get_observation_evidence(project_id, observation_id)
        return {
            "status": "ok",
            "project_id": project_id,
            "observation_id": observation_id,
            "evidence": [i.model_dump(mode="json") for i in items],
        }
    except (ProjectNotFoundError, ObservationNotFoundError) as exc:
        return {"status": "error", "error_code": "NOT_FOUND", "message": str(exc)}


@mcp.tool()
def verify_installation(
    project_id: str,
    observation_ids: list[str],
    intent: str = "INSTALLATION_CHECK",
    asset_tag_hint: str | None = None,
    location_marker: str | None = None,
) -> dict:
    """Run evidence-grounded contextual verification for persisted site observations."""
    service = get_inspection_service()
    try:
        parsed_intent = InspectionIntent(intent)
    except ValueError:
        return {"status": "error", "error_code": "INVALID_INTENT", "message": f"Unknown intent '{intent}'."}
    try:
        res = service.create_inspection(
            project_id=project_id,
            observation_ids=observation_ids,
            intent=parsed_intent,
            asset_tag_hint=asset_tag_hint,
            location_marker=location_marker,
        )
        return {"status": "ok", "inspection": res.model_dump(mode="json")}
    except (ProjectNotFoundError, ObservationNotFoundError) as exc:
        return {"status": "error", "error_code": "NOT_FOUND", "message": str(exc)}


@mcp.tool()
def get_inspection_status(project_id: str, inspection_id: str) -> dict:
    """Retrieve a persisted contextual inspection result, findings, and evidence references."""
    service = get_inspection_service()
    try:
        res = service.get_inspection(project_id, inspection_id)
        return {"status": "ok", "inspection": res.model_dump(mode="json")}
    except (ProjectNotFoundError, InspectionNotFoundError) as exc:
        return {"status": "error", "error_code": "NOT_FOUND", "message": str(exc)}


@mcp.tool()
def provide_inspection_evidence(
    project_id: str,
    inspection_id: str,
    observation_ids: list[str],
    location_marker: str | None = None,
) -> dict:
    """Supplement an existing inspection with new observations and re-evaluate."""
    service = get_inspection_service()
    try:
        res = service.add_evidence_and_reevaluate(
            project_id=project_id,
            inspection_id=inspection_id,
            observation_ids=observation_ids,
            location_marker=location_marker,
        )
        return {"status": "ok", "inspection": res.model_dump(mode="json")}
    except (ProjectNotFoundError, InspectionNotFoundError, ObservationNotFoundError) as exc:
        return {"status": "error", "error_code": "NOT_FOUND", "message": str(exc)}


@mcp.tool()
def analyze_schedule_impact(project_id: str, inspection_id: str) -> dict:
    """Retrieve downstream schedule dependency exposure for an existing inspection."""
    service = get_inspection_service()
    try:
        res = service.get_inspection(project_id, inspection_id)
        return {
            "status": "ok",
            "project_id": project_id,
            "inspection_id": inspection_id,
            "schedule_impact": res.schedule_impact.model_dump(mode="json") if res.schedule_impact else None,
        }
    except (ProjectNotFoundError, InspectionNotFoundError) as exc:
        return {"status": "error", "error_code": "NOT_FOUND", "message": str(exc)}


@mcp.tool()
def evaluate_counterfactual(
    project_id: str,
    inspection_id: str,
    proposed_location_marker: str | None = None,
    proposed_asset_tag: str | None = None,
) -> dict:
    """Simulate a hypothetical corrective action without mutating project records."""
    service = get_inspection_service()
    try:
        sim = service.run_counterfactual(
            project_id=project_id,
            inspection_id=inspection_id,
            proposed_location_marker=proposed_location_marker,
            proposed_asset_tag=proposed_asset_tag,
        )
        return {"status": "ok", "counterfactual": sim.model_dump(mode="json")}
    except (ProjectNotFoundError, InspectionNotFoundError) as exc:
        return {"status": "error", "error_code": "NOT_FOUND", "message": str(exc)}


@mcp.tool()
def start_investigation(
    project_id: str,
    intent: str = "INSTALLATION_CHECK",
    objective: str = "Pre-installation contextual verification",
    observation_ids: list[str] | None = None,
    images_base64: list[str] | None = None,
    location_marker: str | None = None,
    asset_tag_hint: str | None = None,
) -> dict:
    """Start a bounded, persistent adaptive ARGUS investigation."""
    service = get_investigation_service()
    try:
        parsed_intent = InspectionIntent(intent)
    except ValueError:
        return {"status": "error", "error_code": "INVALID_INTENT", "message": f"Unknown intent '{intent}'."}
    try:
        payloads = _decode_base64_images(images_base64) if images_base64 else None
        run = service.start_investigation(
            project_id=project_id,
            intent=parsed_intent,
            objective=objective,
            observation_ids=observation_ids,
            image_payloads=payloads,
            location_marker=location_marker,
            asset_tag_hint=asset_tag_hint,
        )
        return {"status": "ok", "agent_run": run.model_dump(mode="json")}
    except (ProjectNotFoundError, ObservationNotFoundError) as exc:
        return {"status": "error", "error_code": "NOT_FOUND", "message": str(exc)}
    except ImageIngestionError as exc:
        return {"status": "error", "error_code": "INVALID_IMAGE", "message": str(exc)}


@mcp.tool()
def resume_investigation(
    project_id: str,
    run_id: str,
    observation_ids: list[str] | None = None,
    images_base64: list[str] | None = None,
    location_marker: str | None = None,
    asset_tag_hint: str | None = None,
) -> dict:
    """Resume a paused or existing adaptive investigation with new evidence."""
    service = get_investigation_service()
    try:
        payloads = _decode_base64_images(images_base64) if images_base64 else None
        run = service.resume_investigation(
            project_id=project_id,
            run_id=run_id,
            observation_ids=observation_ids,
            image_payloads=payloads,
            location_marker=location_marker,
            asset_tag_hint=asset_tag_hint,
        )
        return {"status": "ok", "agent_run": run.model_dump(mode="json")}
    except (ProjectNotFoundError, AgentRunNotFoundError, ObservationNotFoundError) as exc:
        return {"status": "error", "error_code": "NOT_FOUND", "message": str(exc)}
    except (InvalidStateTransitionError, ImageIngestionError) as exc:
        return {"status": "error", "error_code": "INVALID_STATE", "message": str(exc)}


@mcp.tool()
def get_investigation_status(project_id: str, run_id: str) -> dict:
    """Retrieve persistent adaptive agent run state, verdict, findings, and evidence requests."""
    service = get_investigation_service()
    try:
        run = service.get_run(project_id, run_id)
        return {"status": "ok", "agent_run": run.model_dump(mode="json")}
    except (ProjectNotFoundError, AgentRunNotFoundError) as exc:
        return {"status": "error", "error_code": "NOT_FOUND", "message": str(exc)}


@mcp.tool()
def get_investigation_trace(project_id: str, run_id: str) -> dict:
    """Retrieve structured tool execution trace and budget consumption for an agent run."""
    service = get_investigation_service()
    try:
        run = service.get_run(project_id, run_id)
        return {
            "status": "ok",
            "run_id": run_id,
            "state": run.state.value,
            "budget_used": run.budget_used.model_dump(mode="json"),
            "tool_history": [t.model_dump(mode="json") for t in run.tool_history],
        }
    except (ProjectNotFoundError, AgentRunNotFoundError) as exc:
        return {"status": "error", "error_code": "NOT_FOUND", "message": str(exc)}


@mcp.tool()
def get_asset_history(project_id: str, asset_id_or_tag: str) -> dict:
    """Retrieve project-scoped contextual memory timeline for an equipment asset."""
    service = get_memory_service()
    try:
        return {"status": "ok", "history": service.get_asset_history(project_id, asset_id_or_tag)}
    except (ProjectNotFoundError, KeyError) as exc:
        return {"status": "error", "error_code": "NOT_FOUND", "message": str(exc)}


def main() -> None:
    """Run the ARGUS MCP server over stdio transport."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
