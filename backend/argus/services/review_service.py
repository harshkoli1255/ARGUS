"""Human-in-the-loop persistent review queue service."""

import uuid
from datetime import UTC, datetime
from enum import StrEnum

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from argus.models.tables import ReviewItemRow
from argus.schemas.inspection import EvidenceReference, InspectionResult


class ReviewStatus(StrEnum):
    """Explicit human-review workflow states."""

    OPEN = "OPEN"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    EVIDENCE_REQUESTED = "EVIDENCE_REQUESTED"
    REVIEWED = "REVIEWED"
    DISMISSED_WITH_REASON = "DISMISSED_WITH_REASON"


class ReviewQueueItem(BaseModel):
    """Persistent review item (acknowledging never grants engineering clearance)."""

    review_id: str
    project_id: str
    inspection_id: str
    run_id: str | None = None
    status: ReviewStatus = ReviewStatus.OPEN
    reason_needed: str
    related_findings: list[str] = Field(default_factory=list)
    evidence_references: list[EvidenceReference] = Field(default_factory=list)
    current_uncertainty: str = ""
    available_actions: list[str] = Field(default_factory=list)
    resolution_notes: str | None = None
    engineering_clearance_granted: bool = False
    audit_history: list[dict] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ReviewService:
    """Manages project-scoped human-in-the-loop review items."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def create_from_inspection(
        self, result: InspectionResult, run_id: str | None = None
    ) -> ReviewQueueItem:
        """Create or update a review item for a consequential or unresolved inspection."""
        with self._session_factory() as session:
            stmt = select(ReviewItemRow).where(
                ReviewItemRow.project_id == result.project_id,
                ReviewItemRow.inspection_id == result.inspection_id,
            )
            existing = session.scalars(stmt).first()
            if existing is not None:
                return ReviewQueueItem.model_validate_json(existing.item_json)

            item = ReviewQueueItem(
                review_id=f"REV-{uuid.uuid4().hex[:10].upper()}",
                project_id=result.project_id,
                inspection_id=result.inspection_id,
                run_id=run_id,
                status=ReviewStatus.OPEN,
                reason_needed=f"Inspection verdict '{result.status.value}' requires human review.",
                related_findings=[f.finding_id for f in result.findings],
                evidence_references=result.evidence_references,
                current_uncertainty="; ".join(u.summary for u in result.unresolved_findings),
                available_actions=[
                    "ACKNOWLEDGE",
                    "REQUEST_EVIDENCE",
                    "MARK_REVIEWED_WITH_REASON",
                    "DISMISS_WITH_REASON",
                ],
                engineering_clearance_granted=False,
                audit_history=[
                    {
                        "timestamp": datetime.now(UTC).isoformat(),
                        "event": "REVIEW_OPENED",
                        "verdict": result.status.value,
                    }
                ],
            )
            session.add(
                ReviewItemRow(
                    review_id=item.review_id,
                    project_id=item.project_id,
                    inspection_id=item.inspection_id,
                    run_id=item.run_id,
                    status=item.status.value,
                    item_json=item.model_dump_json(),
                )
            )
            session.commit()
            return item

    def list_queue(self, project_id: str) -> list[ReviewQueueItem]:
        """List all review items for a project."""
        with self._session_factory() as session:
            stmt = (
                select(ReviewItemRow)
                .where(ReviewItemRow.project_id == project_id)
                .order_by(ReviewItemRow.created_at.desc())
            )
            rows = session.scalars(stmt).all()
            return [ReviewQueueItem.model_validate_json(r.item_json) for r in rows]

    def update_status(
        self,
        project_id: str,
        review_id: str,
        new_status: ReviewStatus,
        reason: str,
    ) -> ReviewQueueItem:
        """Update review status; requires a documented reason for REVIEWED/DISMISSED."""
        if new_status in (ReviewStatus.REVIEWED, ReviewStatus.DISMISSED_WITH_REASON) and not reason.strip():
            raise ValueError("A documented resolution reason is required to resolve or dismiss a review item.")

        with self._session_factory() as session:
            stmt = select(ReviewItemRow).where(
                ReviewItemRow.review_id == review_id,
                ReviewItemRow.project_id == project_id,
            )
            row = session.scalars(stmt).first()
            if row is None:
                raise LookupError(f"Review item '{review_id}' not found in project '{project_id}'.")

            item = ReviewQueueItem.model_validate_json(row.item_json)
            prev = item.status
            item.status = new_status
            item.resolution_notes = reason
            item.engineering_clearance_granted = False
            item.updated_at = datetime.now(UTC)
            item.audit_history.append(
                {
                    "timestamp": item.updated_at.isoformat(),
                    "from": prev.value,
                    "to": new_status.value,
                    "reason": reason,
                }
            )
            row.status = new_status.value
            row.item_json = item.model_dump_json()
            row.updated_at = item.updated_at
            session.commit()
            return item
