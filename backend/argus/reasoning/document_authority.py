"""Document authority and revision resolution engine.

Never allows a newer DRAFT or UNAPPROVED revision to override an older APPROVED/IFC revision.
Flags conflicting approved revisions for human review.
"""

from datetime import datetime

from argus.schemas.domain import Document, DocumentRevision
from argus.schemas.inspection import DocumentAuthorityResult, EvidenceReference

_APPROVED_STATUSES = {"APPROVED", "ISSUED_FOR_CONSTRUCTION", "IFC"}
_DRAFT_STATUSES = {"DRAFT", "DRAFT_UNAPPROVED", "PENDING_REVIEW", "IN_REVIEW"}
_SUPERSEDED_STATUSES = {"SUPERSEDED", "OBSOLETE", "REJECTED"}


def resolve_document_authority(
    documents: list[Document],
    doc_type_filter: str | None = None,
    as_of_date: str | None = None,
) -> DocumentAuthorityResult:
    """Resolve the authoritative approved revision across project documents."""
    target_docs = [
        d for d in documents if doc_type_filter is None or d.doc_type == doc_type_filter
    ]
    if not target_docs:
        return DocumentAuthorityResult(
            selection_rationale="No matching controlled documents found in project context.",
            conflicts=["MISSING_PROJECT_CONTEXT: No controlled documents available."],
        )

    cutoff = as_of_date or datetime.now().date().isoformat()
    selected_doc: Document | None = None
    selected_rev: DocumentRevision | None = None
    approved_candidates: list[tuple[Document, DocumentRevision]] = []
    superseded: list[str] = []
    excluded_drafts: list[str] = []
    conflicts: list[str] = []

    for doc in target_docs:
        for rev in doc.revisions:
            status_up = rev.status.upper()
            if rev.issued_date > cutoff:
                excluded_drafts.append(f"{doc.document_id}:{rev.revision} (future effective date)")
                continue
            if status_up in _APPROVED_STATUSES:
                approved_candidates.append((doc, rev))
            elif status_up in _DRAFT_STATUSES:
                excluded_drafts.append(f"{doc.document_id}:{rev.revision} ({rev.status})")
            elif status_up in _SUPERSEDED_STATUSES:
                superseded.append(f"{doc.document_id}:{rev.revision} ({rev.status})")
            else:
                conflicts.append(
                    f"Unknown approval status '{rev.status}' on {doc.document_id}:{rev.revision}."
                )

    if len(approved_candidates) > 1:
        # Sort by issued_date descending; flag if multiple distinct documents/revisions claim IFC on same type
        approved_candidates.sort(key=lambda pair: pair[1].issued_date, reverse=True)
        same_doc_approved = [
            f"{d.document_id}:{r.revision}"
            for d, r in approved_candidates
            if d.document_id == approved_candidates[0][0].document_id
        ]
        if len(same_doc_approved) > 1:
            conflicts.append(
                f"Conflicting approved revisions on {approved_candidates[0][0].document_id}: {same_doc_approved}"
            )

    if approved_candidates:
        selected_doc, selected_rev = approved_candidates[0]
        rationale = (
            f"Selected approved revision {selected_rev.revision} ({selected_rev.status}, "
            f"issued {selected_rev.issued_date}) on {selected_doc.document_id}."
        )
        ev_ref = EvidenceReference(
            source_id=f"DOC-AUTH-{selected_doc.document_id}-{selected_rev.revision}",
            source_type="document",
            document_name=selected_doc.title,
            record_identifier=selected_doc.document_id,
            excerpt=selected_rev.summary,
            document_revision=selected_rev.revision,
            provenance="document_revision_metadata",
            content_hash=selected_rev.content_hash,
        )
        return DocumentAuthorityResult(
            selected_document_id=selected_doc.document_id,
            selected_revision=selected_rev.revision,
            selection_rationale=rationale,
            superseded_revisions=superseded,
            excluded_drafts=excluded_drafts,
            conflicts=conflicts,
            evidence_refs=[ev_ref],
        )

    return DocumentAuthorityResult(
        selected_document_id=target_docs[0].document_id,
        selected_revision=None,
        selection_rationale="No approved/IFC revision found; only unapproved drafts or superseded revisions exist.",
        superseded_revisions=superseded,
        excluded_drafts=excluded_drafts,
        conflicts=conflicts + ["UNAPPROVED_DOCUMENT: No approved revision available."],
    )
