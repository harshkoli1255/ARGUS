"""Persistence repositories for projects, inspections, observations, and audit events."""

import json
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from argus.models.tables import (
    AuditEventRow,
    InspectionRow,
    ObservationEvidenceRow,
    ObservationRow,
    ProjectRow,
)
from argus.schemas.domain import Project
from argus.schemas.inspection import AuditEvent, IngestedImageRecord, PerceptionResult


class ProjectRepository:
    """Data access for persisted projects."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def upsert(self, project: Project) -> ProjectRow:
        """Insert or update a project record."""
        existing = self.session.get(ProjectRow, project.project_id)
        if existing is None:
            row = ProjectRow(
                project_id=project.project_id,
                name=project.name,
                facility_type=project.facility_type,
                is_synthetic=project.is_synthetic,
                provenance_note=project.provenance_note,
            )
            self.session.add(row)
        else:
            existing.name = project.name
            existing.facility_type = project.facility_type
            existing.is_synthetic = project.is_synthetic
            existing.provenance_note = project.provenance_note
            row = existing
        self.session.commit()
        return row

    def list_all(self) -> list[ProjectRow]:
        """Return all persisted projects."""
        return list(self.session.scalars(select(ProjectRow)).all())


class InspectionRepository:
    """Data access for inspections and immutable audit events."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def create_inspection(
        self,
        inspection_id: str,
        project_id: str,
        status: str,
        asset_tag_hint: str | None = None,
        location_marker: str | None = None,
        payload: dict | None = None,
    ) -> InspectionRow:
        """Persist a new inspection record."""
        row = InspectionRow(
            inspection_id=inspection_id,
            project_id=project_id,
            status=status,
            asset_tag_hint=asset_tag_hint,
            location_marker=location_marker,
            payload_json=json.dumps(payload or {}),
        )
        self.session.add(row)
        self.session.commit()
        return row

    def get_inspection(self, inspection_id: str) -> InspectionRow | None:
        """Fetch an inspection by ID."""
        return self.session.get(InspectionRow, inspection_id)

    def append_audit_event(self, event: AuditEvent) -> AuditEventRow:
        """Append an immutable audit event."""
        row = AuditEventRow(
            event_id=event.event_id,
            inspection_id=event.inspection_id,
            actor=event.actor,
            event_type=event.event_type,
            from_status=event.from_status.value if event.from_status else None,
            to_status=event.to_status.value if event.to_status else None,
            details_json=json.dumps(event.details),
            timestamp=event.timestamp,
        )
        self.session.add(row)
        self.session.commit()
        return row

    def list_audit_events(self, inspection_id: str) -> list[AuditEventRow]:
        """List audit events for an inspection ordered by timestamp."""
        stmt = (
            select(AuditEventRow)
            .where(AuditEventRow.inspection_id == inspection_id)
            .order_by(AuditEventRow.timestamp.asc())
        )
        return list(self.session.scalars(stmt).all())


class ObservationRepository:
    """Data access for physical observations and sanitized evidence images."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def save_observation(self, result: PerceptionResult) -> ObservationRow:
        """Insert or update a persisted observation result."""
        existing = self.session.get(ObservationRow, result.observation_id)
        serialized = result.model_dump_json()
        if existing is None:
            row = ObservationRow(
                observation_id=result.observation_id,
                project_id=result.project_id,
                perception_status=result.perception_status.value,
                degraded_mode=result.degraded_mode,
                result_json=serialized,
            )
            self.session.add(row)
        else:
            existing.perception_status = result.perception_status.value
            existing.degraded_mode = result.degraded_mode
            existing.result_json = serialized
            existing.updated_at = datetime.now(UTC)
            row = existing
        self.session.commit()
        return row

    def get_observation(self, project_id: str, observation_id: str) -> PerceptionResult | None:
        """Retrieve a project-scoped observation result."""
        stmt = select(ObservationRow).where(
            ObservationRow.observation_id == observation_id,
            ObservationRow.project_id == project_id,
        )
        row = self.session.scalars(stmt).first()
        if row is None:
            return None
        return PerceptionResult.model_validate_json(row.result_json)

    def save_image_evidence(self, record: IngestedImageRecord) -> ObservationEvidenceRow:
        """Persist sanitized evidence image metadata."""
        existing = self.session.get(ObservationEvidenceRow, record.image_id)
        if existing is not None:
            return existing
        row = ObservationEvidenceRow(
            image_id=record.image_id,
            observation_id=record.observation_id,
            project_id=record.project_id,
            relative_path=record.relative_path,
            content_hash=record.content_hash,
            mime_type=record.mime_type,
            width=record.width,
            height=record.height,
            metadata_stripped=record.metadata_stripped,
            record_json=record.model_dump_json(),
            server_received_at=record.server_received_at,
        )
        self.session.add(row)
        self.session.commit()
        return row

    def find_by_hash(self, project_id: str, content_hash: str) -> ObservationEvidenceRow | None:
        """Find an existing evidence image in the same project by SHA-256 hash."""
        stmt = select(ObservationEvidenceRow).where(
            ObservationEvidenceRow.project_id == project_id,
            ObservationEvidenceRow.content_hash == content_hash,
        )
        return self.session.scalars(stmt).first()

    def list_evidence_for_observation(
        self, project_id: str, observation_id: str
    ) -> list[IngestedImageRecord]:
        """List all persisted evidence image records for an observation."""
        stmt = (
            select(ObservationEvidenceRow)
            .where(
                ObservationEvidenceRow.project_id == project_id,
                ObservationEvidenceRow.observation_id == observation_id,
            )
            .order_by(ObservationEvidenceRow.server_received_at.asc())
        )
        rows = self.session.scalars(stmt).all()
        return [IngestedImageRecord.model_validate_json(r.record_json) for r in rows]
