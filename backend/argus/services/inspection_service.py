"""Unified InspectionService shared by HTTP API and MCP server."""

import json
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from argus.models.tables import InspectionRow
from argus.reasoning.counterfactual import evaluate_counterfactual
from argus.reasoning.decision_engine import run_contextual_reasoning
from argus.repositories.persistence import InspectionRepository
from argus.schemas.inspection import (
    AuditEvent,
    CounterfactualResult,
    InspectionIntent,
    InspectionResult,
)
from argus.services.context_service import ProjectContextService
from argus.services.observation_service import ObservationService


class InspectionNotFoundError(LookupError):
    """Raised when an inspection ID does not exist under the given project."""


class InspectionService:
    """Executes, persists, re-evaluates, and explains contextual inspections."""

    def __init__(
        self,
        session_factory: sessionmaker[Session],
        context_service: ProjectContextService,
        observation_service: ObservationService,
    ) -> None:
        self._session_factory = session_factory
        self._context_service = context_service
        self._observation_service = observation_service

    def _save_result(self, result: InspectionResult, event_type: str) -> None:
        with self._session_factory() as session:
            existing = session.get(InspectionRow, result.inspection_id)
            if existing is None:
                row = InspectionRow(
                    inspection_id=result.inspection_id,
                    project_id=result.project_id,
                    status=result.status.value,
                    asset_tag_hint=result.matched_asset.tag_number if result.matched_asset else None,
                    location_marker=(
                        result.spatial_verification.observed_location_id
                        if result.spatial_verification
                        else None
                    ),
                    payload_json=result.model_dump_json(),
                )
                session.add(row)
                from_status = None
            else:
                from_status = None
                existing.status = result.status.value
                existing.payload_json = result.model_dump_json()
            session.commit()

            InspectionRepository(session).append_audit_event(
                AuditEvent(
                    event_id=f"EVT-{uuid.uuid4().hex[:10].upper()}",
                    inspection_id=result.inspection_id,
                    actor="argus-reasoning",
                    event_type=event_type,
                    from_status=from_status,
                    to_status=result.status,
                    details={
                        "result_version": result.result_version,
                        "observation_ids": result.observation_ids,
                        "finding_count": len(result.findings),
                    },
                )
            )

    def create_inspection(
        self,
        project_id: str,
        observation_ids: list[str],
        intent: InspectionIntent = InspectionIntent.INSTALLATION_CHECK,
        asset_tag_hint: str | None = None,
        location_marker: str | None = None,
    ) -> InspectionResult:
        """Create and execute a new contextual inspection from persisted observations."""
        bundle = self._context_service.get_context(project_id=project_id)
        graph = self._context_service.get_graph(project_id)
        observations = [
            self._observation_service.get_observation(project_id, oid) for oid in observation_ids
        ]
        inspection_id = f"INSP-{uuid.uuid4().hex[:10].upper()}"
        result = run_contextual_reasoning(
            inspection_id=inspection_id,
            bundle=bundle,
            graph=graph,
            observations=observations,
            intent=intent,
            asset_tag_hint=asset_tag_hint,
            user_location_marker=location_marker,
            result_version=1,
        )
        self._save_result(result, "INSPECTION_CREATED")
        return result

    def list_inspections(self, project_id: str) -> list[InspectionResult]:
        """List all persisted inspections for a project."""
        self._context_service.get_context(project_id=project_id)
        with self._session_factory() as session:
            stmt = select(InspectionRow).where(InspectionRow.project_id == project_id)
            rows = session.scalars(stmt).all()
            out: list[InspectionResult] = []
            for r in rows:
                if r.payload_json and r.payload_json != "{}":
                    data = json.loads(r.payload_json)
                    if "inspection_id" in data:
                        out.append(InspectionResult.model_validate(data))
            return out

    def get_inspection(self, project_id: str, inspection_id: str) -> InspectionResult:
        """Retrieve a project-scoped persisted inspection."""
        self._context_service.get_context(project_id=project_id)
        with self._session_factory() as session:
            stmt = select(InspectionRow).where(
                InspectionRow.inspection_id == inspection_id,
                InspectionRow.project_id == project_id,
            )
            row = session.scalars(stmt).first()
            if row is None or not row.payload_json or row.payload_json == "{}":
                raise InspectionNotFoundError(
                    f"Inspection '{inspection_id}' not found in project '{project_id}'."
                )
            return InspectionResult.model_validate_json(row.payload_json)

    def add_evidence_and_reevaluate(
        self,
        project_id: str,
        inspection_id: str,
        observation_ids: list[str] | None = None,
        location_marker: str | None = None,
    ) -> InspectionResult:
        """Supplement an inspection with new observation IDs and re-run verification."""
        prior = self.get_inspection(project_id, inspection_id)
        merged_obs_ids = list(dict.fromkeys(prior.observation_ids + (observation_ids or [])))
        bundle = self._context_service.get_context(project_id=project_id)
        graph = self._context_service.get_graph(project_id)
        observations = [
            self._observation_service.get_observation(project_id, oid) for oid in merged_obs_ids
        ]
        updated = run_contextual_reasoning(
            inspection_id=inspection_id,
            bundle=bundle,
            graph=graph,
            observations=observations,
            intent=prior.intent,
            user_location_marker=location_marker,
            result_version=prior.result_version + 1,
        )
        self._save_result(updated, "INSPECTION_REEVALUATED")
        return updated

    def run_counterfactual(
        self,
        project_id: str,
        inspection_id: str,
        proposed_location_marker: str | None = None,
        proposed_asset_tag: str | None = None,
    ) -> CounterfactualResult:
        """Evaluate a hypothetical corrective action without mutating state."""
        current = self.get_inspection(project_id, inspection_id)
        bundle = self._context_service.get_context(project_id=project_id)
        graph = self._context_service.get_graph(project_id)
        observations = [
            self._observation_service.get_observation(project_id, oid)
            for oid in current.observation_ids
        ]
        return evaluate_counterfactual(
            current_result=current,
            bundle=bundle,
            graph=graph,
            observations=observations,
            proposed_location_marker=proposed_location_marker,
            proposed_asset_tag=proposed_asset_tag,
        )
