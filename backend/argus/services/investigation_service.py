"""Unified InvestigationService managing persistent, resumable adaptive agent runs."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from argus.models.tables import AgentRunRow
from argus.schemas.inspection import InspectionIntent
from argus.services.context_service import ProjectContextService
from argus.services.inspection_service import InspectionService
from argus.services.observation_service import ObservationService
from argus.services.review_service import ReviewService
from argus.workflows.agent_orchestrator import AdaptiveAgentOrchestrator
from argus.workflows.agent_state import (
    AgentRunRecord,
    AgentRunState,
    ExecutionBudget,
    assert_valid_transition,
)


class AgentRunNotFoundError(LookupError):
    """Raised when an agent run ID does not exist under the given project."""


class InvestigationService:
    """Coordinates persistent adaptive investigations across HTTP and MCP interfaces."""

    def __init__(
        self,
        session_factory: sessionmaker[Session],
        context_service: ProjectContextService,
        observation_service: ObservationService,
        inspection_service: InspectionService,
        review_service: ReviewService,
    ) -> None:
        self._session_factory = session_factory
        self._context_service = context_service
        self._review_service = review_service
        self._orchestrator = AdaptiveAgentOrchestrator(
            context_service=context_service,
            observation_service=observation_service,
            inspection_service=inspection_service,
        )

    @property
    def orchestrator(self) -> AdaptiveAgentOrchestrator:
        """Expose underlying orchestrator."""
        return self._orchestrator

    def _save_run(self, run: AgentRunRecord) -> None:
        with self._session_factory() as session:
            existing = session.get(AgentRunRow, run.run_id)
            serialized = run.model_dump_json()
            if existing is None:
                session.add(
                    AgentRunRow(
                        run_id=run.run_id,
                        project_id=run.project_id,
                        inspection_id=run.inspection_id,
                        state=run.state.value,
                        run_json=serialized,
                    )
                )
            else:
                existing.inspection_id = run.inspection_id
                existing.state = run.state.value
                existing.run_json = serialized
                existing.updated_at = datetime.now(UTC)
            session.commit()

        if run.inspection_result and run.state in (
            AgentRunState.AWAITING_HUMAN_REVIEW,
            AgentRunState.COMPLETED,
        ) and (run.inspection_result.findings or run.inspection_result.human_review_required):
            self._review_service.create_from_inspection(run.inspection_result, run_id=run.run_id)

    def start_investigation(
        self,
        project_id: str,
        intent: InspectionIntent = InspectionIntent.INSTALLATION_CHECK,
        objective: str = "Pre-installation contextual verification",
        observation_ids: list[str] | None = None,
        image_payloads: list[bytes] | None = None,
        location_marker: str | None = None,
        asset_tag_hint: str | None = None,
        notes: str | None = None,
        budget: ExecutionBudget | None = None,
    ) -> AgentRunRecord:
        """Create and execute a new persistent adaptive investigation."""
        self._context_service.get_context(project_id=project_id)
        run = AgentRunRecord(
            run_id=f"RUN-{uuid.uuid4().hex[:10].upper()}",
            project_id=project_id,
            intent=intent,
            objective=objective,
            observation_ids=list(observation_ids or []),
            budget=budget or ExecutionBudget(),
        )
        run = self._orchestrator.execute_run(
            run,
            image_payloads=image_payloads,
            location_marker=location_marker,
            asset_tag_hint=asset_tag_hint,
            notes=notes,
        )
        self._save_run(run)
        return run

    def resume_investigation(
        self,
        project_id: str,
        run_id: str,
        observation_ids: list[str] | None = None,
        image_payloads: list[bytes] | None = None,
        location_marker: str | None = None,
        asset_tag_hint: str | None = None,
        notes: str | None = None,
    ) -> AgentRunRecord:
        """Resume an existing investigation with new evidence while preserving history."""
        run = self.get_run(project_id, run_id)
        for oid in observation_ids or []:
            if oid not in run.observation_ids:
                run.observation_ids.append(oid)
        run = self._orchestrator.execute_run(
            run,
            image_payloads=image_payloads,
            location_marker=location_marker,
            asset_tag_hint=asset_tag_hint,
            notes=notes,
        )
        self._save_run(run)
        return run

    def cancel_investigation(self, project_id: str, run_id: str) -> AgentRunRecord:
        """Cancel an active or paused investigation."""
        run = self.get_run(project_id, run_id)
        assert_valid_transition(run.state, AgentRunState.CANCELLED)
        run.state = AgentRunState.CANCELLED
        run.updated_at = datetime.now(UTC)
        self._save_run(run)
        return run

    def get_run(self, project_id: str, run_id: str) -> AgentRunRecord:
        """Retrieve a project-scoped persisted AgentRunRecord."""
        self._context_service.get_context(project_id=project_id)
        with self._session_factory() as session:
            stmt = select(AgentRunRow).where(
                AgentRunRow.run_id == run_id,
                AgentRunRow.project_id == project_id,
            )
            row = session.scalars(stmt).first()
            if row is None:
                raise AgentRunNotFoundError(
                    f"Agent run '{run_id}' not found in project '{project_id}'."
                )
            return AgentRunRecord.model_validate_json(row.run_json)

    def list_runs(self, project_id: str) -> list[AgentRunRecord]:
        """List all persisted agent runs for a project."""
        self._context_service.get_context(project_id=project_id)
        with self._session_factory() as session:
            stmt = (
                select(AgentRunRow)
                .where(AgentRunRow.project_id == project_id)
                .order_by(AgentRunRow.created_at.desc())
            )
            rows = session.scalars(stmt).all()
            return [AgentRunRecord.model_validate_json(r.run_json) for r in rows]
