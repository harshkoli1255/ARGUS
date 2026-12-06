"""Perception, observation, evidence, trust, and audit data contracts."""

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, Field

from argus.schemas.domain import SchemaBase


class InspectionStatus(StrEnum):
    """Explicit inspection outcome states.

    VERIFIED_AGAINST_RECORDS means observed data matches current records;
    it is NEVER an engineering or safety clearance.
    """

    VERIFIED_AGAINST_RECORDS = "VERIFIED_AGAINST_RECORDS"
    MISMATCH_DETECTED = "MISMATCH_DETECTED"
    NEEDS_MORE_EVIDENCE = "NEEDS_MORE_EVIDENCE"
    HUMAN_REVIEW_REQUIRED = "HUMAN_REVIEW_REQUIRED"
    PROCESSING_FAILED = "PROCESSING_FAILED"


class PerceptionStatus(StrEnum):
    """Perception-stage status (distinct from final engineering verification)."""

    OBSERVATION_READY = "OBSERVATION_READY"
    PARTIAL_OBSERVATION = "PARTIAL_OBSERVATION"
    NEEDS_MORE_EVIDENCE = "NEEDS_MORE_EVIDENCE"
    HUMAN_REVIEW_REQUIRED = "HUMAN_REVIEW_REQUIRED"
    PROCESSING_FAILED = "PROCESSING_FAILED"


class AttributeEvidenceState(StrEnum):
    """Evidence state for an individual extracted/fused attribute."""

    OBSERVED = "OBSERVED"
    INFERRED = "INFERRED"
    CORROBORATED = "CORROBORATED"
    CONFLICTING = "CONFLICTING"
    UNREADABLE = "UNREADABLE"
    UNKNOWN = "UNKNOWN"


class BoundingRegion(BaseModel):
    """Normalized image bounding box (0.0 to 1.0)."""

    x: float = Field(ge=0.0, le=1.0)
    y: float = Field(ge=0.0, le=1.0)
    w: float = Field(ge=0.0, le=1.0)
    h: float = Field(ge=0.0, le=1.0)


class EvidenceReference(SchemaBase):
    """Traceable citation supporting a finding or extracted observation."""

    source_id: str
    source_type: Literal[
        "image",
        "document",
        "po_record",
        "spec",
        "schedule",
        "delivery",
        "qr_code",
        "voice_transcript",
    ]
    document_name: str
    page_number: int | None = Field(default=None, ge=1)
    record_identifier: str | None = None
    excerpt: str
    bounding_region: BoundingRegion | None = None
    timestamp: datetime | None = None
    document_revision: str | None = None
    provenance: str
    content_hash: str | None = None


class ExtractedAttribute(BaseModel):
    """Structured attribute extracted from a physical observation."""

    name: str
    value: Any
    unit: str | None = None
    raw_text: str | None = None
    extraction_method: str
    confidence_factor: float = Field(ge=0.0, le=1.0)
    source_image_id: str | None = None
    bounding_region: BoundingRegion | None = None
    evidence_state: AttributeEvidenceState = AttributeEvidenceState.OBSERVED


class PhysicalObservation(SchemaBase):
    """Sanitized physical observation captured on site."""

    observation_id: str
    inspection_id: str
    observed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    modality: Literal["image", "text", "qr", "voice_transcript"]
    location_marker: str | None = None
    observed_attributes: list[ExtractedAttribute] = Field(default_factory=list)
    evidence_refs: list[EvidenceReference] = Field(default_factory=list)
    metadata_stripped: bool = True


class EntityMatch(BaseModel):
    """Candidate equipment asset match."""

    asset_id: str
    tag_number: str
    match_score: float = Field(ge=0.0, le=1.0)
    match_reasons: list[str] = Field(default_factory=list)
    ambiguous: bool = False


class InspectionFinding(BaseModel):
    """Individual discrepancy or verification finding with mandatory citations."""

    finding_id: str
    category: Literal["identity", "location", "specification", "revision", "schedule", "quality"]
    severity: Literal["info", "warning", "critical"]
    summary: str
    observed_value: Any = None
    expected_value: Any = None
    evidence_refs: list[EvidenceReference] = Field(min_length=1)
    recommended_action: str


class ConfidenceAssessment(BaseModel):
    """Explainable heuristic confidence (explicitly distinct from calibrated probability)."""

    heuristic_score: float = Field(ge=0.0, le=1.0)
    is_calibrated: bool = False
    calibration_note: str = (
        "Heuristic factor-weighted score; not an empirically calibrated probability."
    )
    factors: dict[str, float] = Field(default_factory=dict)


class EvidenceRequest(BaseModel):
    """Specific request for missing or disambiguating site evidence."""

    request_id: str
    missing_field: str
    prompt_for_user: str
    reason: str = ""
    accepted_modalities: list[Literal["image", "text", "qr", "voice_transcript"]]
    priority: Literal["low", "medium", "high"] = "high"
    observation_id: str | None = None


class RuntimeMetadata(BaseModel):
    """Execution telemetry for model usage, latency, and estimated cost."""

    model_name: str | None = None
    latency_ms: float | None = Field(default=None, ge=0.0)
    input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=0, ge=0)
    estimated_cost_usd: float = Field(default=0.0, ge=0.0)


class IngestedImageRecord(SchemaBase):
    """Metadata for a securely ingested and sanitized site photograph."""

    image_id: str
    project_id: str
    observation_id: str
    relative_path: str
    derived_paths: list[str] = Field(default_factory=list)
    mime_type: str
    width: int = Field(ge=1)
    height: int = Field(ge=1)
    byte_size: int = Field(ge=1)
    content_hash: str
    exif_orientation_applied: bool = False
    metadata_stripped: bool = True
    captured_at: datetime | None = None
    user_reported_at: datetime | None = None
    server_received_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    duplicate_of_image_id: str | None = None


class ImageQualityReport(BaseModel):
    """Structured image quality assessment and suggested corrective actions."""

    image_id: str
    width: int
    height: int
    blur_laplacian_var: float
    is_blurry: bool
    mean_brightness: float
    is_too_dark: bool
    is_overexposed: bool
    contrast_std: float
    orientation_warning: bool = False
    overall_quality: Literal["good", "fair", "poor"]
    limitations: list[str] = Field(default_factory=list)
    suggested_actions: list[str] = Field(default_factory=list)
    derived_enhanced_path: str | None = None


class DecodedMarker(BaseModel):
    """QR or barcode decoding result treated as untrusted visible evidence."""

    marker_id: str
    image_id: str
    marker_kind: str = "qr_code"
    raw_payload: str
    parsed_payload: dict[str, Any] | None = None
    marker_role: Literal["equipment", "location", "invalid", "unknown"] = "unknown"
    project_id_in_payload: str | None = None
    identifier_in_payload: str | None = None
    validation_status: Literal[
        "valid",
        "invalid_format",
        "cross_project_mismatch",
        "unknown_identifier",
    ] = "invalid_format"
    bounding_box: BoundingRegion | None = None
    is_physical_colocation_proof: bool = False


class OCRResult(BaseModel):
    """Local OCR extraction output with raw text and uncalibrated heuristic confidence."""

    image_id: str
    provider_available: bool
    provider_name: str
    raw_text: str = ""
    word_count: int = 0
    heuristic_mean_confidence: float | None = None
    preprocessing_applied: list[str] = Field(default_factory=list)
    error: str | None = None


class FusedAttribute(BaseModel):
    """Reconciled attribute combining QR, OCR, Gemini vision, and user hints."""

    name: str
    raw_value: Any
    normalized_value: Any = None
    unit: str | None = None
    evidence_state: AttributeEvidenceState
    extraction_methods: list[str] = Field(default_factory=list)
    source_image_ids: list[str] = Field(default_factory=list)
    image_region: BoundingRegion | None = None
    extracted_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    quality_indicators: list[str] = Field(default_factory=list)
    alternative_values: list[Any] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    conflict_reason: str | None = None


class PerceptionConflict(BaseModel):
    """Explicit contradiction detected across extraction methods or images."""

    conflict_id: str
    attribute_name: str
    summary: str
    conflicting_values: list[Any] = Field(default_factory=list)
    source_methods: list[str] = Field(default_factory=list)
    source_image_ids: list[str] = Field(default_factory=list)
    severity: Literal["warning", "critical"] = "critical"


class ContextComparisonItem(BaseModel):
    """Side-by-side comparison of observed vs. expected project record attribute."""

    attribute: str
    observed_value: Any = None
    expected_value: Any = None
    matches: bool | None = None
    observed_evidence_id: str | None = None
    expected_evidence_id: str | None = None


class VerticalSliceContextMatch(BaseModel):
    """Preliminary exact-match lookup connecting perception to project records."""

    matched: bool
    ambiguous: bool = False
    asset_id: str | None = None
    tag_number: str | None = None
    planned_location_id: str | None = None
    po_number: str | None = None
    spec_id: str | None = None
    comparisons: list[ContextComparisonItem] = Field(default_factory=list)
    note: str
    installation_approved: bool = False


class PerceptionResult(SchemaBase):
    """Structured output of the Phase 2 multimodal perception pipeline."""

    observation_id: str
    project_id: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    images: list[IngestedImageRecord] = Field(default_factory=list)
    quality_reports: list[ImageQualityReport] = Field(default_factory=list)
    ocr_results: list[OCRResult] = Field(default_factory=list)
    decoded_markers: list[DecodedMarker] = Field(default_factory=list)
    extracted_attributes: list[ExtractedAttribute] = Field(default_factory=list)
    normalized_attributes: dict[str, Any] = Field(default_factory=dict)
    fused_attributes: list[FusedAttribute] = Field(default_factory=list)
    evidence_references: list[EvidenceReference] = Field(default_factory=list)
    conflicts: list[PerceptionConflict] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    confidence_assessment: ConfidenceAssessment
    evidence_requests: list[EvidenceRequest] = Field(default_factory=list)
    perception_status: PerceptionStatus
    model_availability: str
    degraded_mode: bool = False
    processing_duration_ms: float = 0.0
    runtime_metadata: RuntimeMetadata = Field(default_factory=RuntimeMetadata)
    vertical_slice_match: VerticalSliceContextMatch | None = None


class InspectionIntent(StrEnum):
    """Explicit workflow intent for an equipment inspection."""

    INSTALLATION_CHECK = "INSTALLATION_CHECK"
    DELIVERY_RECEIVING = "DELIVERY_RECEIVING"
    STORAGE_CHECK = "STORAGE_CHECK"
    GENERAL_OBSERVATION = "GENERAL_OBSERVATION"


class EntityMatchStatus(StrEnum):
    """Entity-resolution outcome states."""

    EXACT_MATCH = "EXACT_MATCH"
    STRONG_MATCH = "STRONG_MATCH"
    AMBIGUOUS_MATCH = "AMBIGUOUS_MATCH"
    CONFLICTING_IDENTIFIERS = "CONFLICTING_IDENTIFIERS"
    NO_MATCH = "NO_MATCH"


class SpecCheckStatus(StrEnum):
    """Attribute-level specification verification statuses."""

    MATCH = "MATCH"
    MISMATCH = "MISMATCH"
    MISSING_OBSERVATION = "MISSING_OBSERVATION"
    MISSING_REQUIREMENT = "MISSING_REQUIREMENT"
    INCOMPARABLE = "INCOMPARABLE"
    CONFLICTING_EVIDENCE = "CONFLICTING_EVIDENCE"
    NOT_APPLICABLE = "NOT_APPLICABLE"


class FindingType(StrEnum):
    """Reusable discrepancy & verification finding taxonomy."""

    ASSET_NOT_FOUND = "ASSET_NOT_FOUND"
    AMBIGUOUS_ASSET_IDENTITY = "AMBIGUOUS_ASSET_IDENTITY"
    CONFLICTING_IDENTIFIERS = "CONFLICTING_IDENTIFIERS"
    EQUIPMENT_MODEL_MISMATCH = "EQUIPMENT_MODEL_MISMATCH"
    EQUIPMENT_CATEGORY_MISMATCH = "EQUIPMENT_CATEGORY_MISMATCH"
    SPECIFICATION_MISMATCH = "SPECIFICATION_MISMATCH"
    REQUIRED_ATTRIBUTE_MISSING = "REQUIRED_ATTRIBUTE_MISSING"
    UNIT_INCOMPATIBILITY = "UNIT_INCOMPATIBILITY"
    LOCATION_MISMATCH = "LOCATION_MISMATCH"
    LOCATION_UNKNOWN = "LOCATION_UNKNOWN"
    LOCATION_EVIDENCE_CONFLICT = "LOCATION_EVIDENCE_CONFLICT"
    STALE_OBSERVATION = "STALE_OBSERVATION"
    DOCUMENT_REVISION_CONFLICT = "DOCUMENT_REVISION_CONFLICT"
    UNAPPROVED_DOCUMENT = "UNAPPROVED_DOCUMENT"
    MISSING_PROJECT_CONTEXT = "MISSING_PROJECT_CONTEXT"
    DELIVERY_QUANTITY_MISMATCH = "DELIVERY_QUANTITY_MISMATCH"
    DUPLICATE_DELIVERY_REFERENCE = "DUPLICATE_DELIVERY_REFERENCE"
    UNRESOLVED_PREREQUISITE = "UNRESOLVED_PREREQUISITE"
    SCHEDULE_DEPENDENCY_EXPOSURE = "SCHEDULE_DEPENDENCY_EXPOSURE"
    INVALID_EVIDENCE_REFERENCE = "INVALID_EVIDENCE_REFERENCE"


class EntityResolutionResult(BaseModel):
    """Output of multi-stage entity resolution."""

    status: EntityMatchStatus
    matched_asset_id: str | None = None
    candidates: list[EntityMatch] = Field(default_factory=list)
    top_margin: float = 0.0
    supporting_evidence: list[str] = Field(default_factory=list)
    contradictory_evidence: list[str] = Field(default_factory=list)
    explanation: str


class DocumentAuthorityResult(BaseModel):
    """Resolved authoritative project document and revision status."""

    selected_document_id: str | None = None
    selected_revision: str | None = None
    selection_rationale: str
    superseded_revisions: list[str] = Field(default_factory=list)
    excluded_drafts: list[str] = Field(default_factory=list)
    conflicts: list[str] = Field(default_factory=list)
    evidence_refs: list[EvidenceReference] = Field(default_factory=list)


class SpecVerificationCheck(BaseModel):
    """Deterministic comparison of a single observed vs. expected specification attribute."""

    attribute: str
    expected_value: Any = None
    observed_value: Any = None
    expected_unit: str | None = None
    observed_unit: str | None = None
    normalized_expected: Any = None
    normalized_observed: Any = None
    operator: str = "=="
    tolerance: str | None = None
    status: SpecCheckStatus
    expected_evidence: EvidenceReference | None = None
    observed_evidence: EvidenceReference | None = None
    explanation: str


class SpatialVerificationResult(BaseModel):
    """Intent-aware spatial verification output."""

    intent: InspectionIntent
    planned_location_id: str | None = None
    observed_location_id: str | None = None
    location_association: Literal[
        "same_observation",
        "user_associated",
        "historical",
        "unknown",
    ] = "unknown"
    status: Literal["MATCH", "MISMATCH", "UNKNOWN", "CONFLICT", "STALE", "STAGED_FOR_INTENT"]
    mismatch_level: Literal["none", "zone", "room", "floor", "cross_project"] = "none"
    explanation: str
    limitations: list[str] = Field(default_factory=list)


class TemporalVerificationResult(BaseModel):
    """Historical observation timeline and freshness verification."""

    timeline: list[dict[str, Any]] = Field(default_factory=list)
    is_stale: bool = False
    movement_detected: bool = False
    explanation: str


class DeliveryReconciliationResult(BaseModel):
    """PO vs. recorded delivery vs. physical observation quantity reconciliation."""

    ordered_quantity: int | None = None
    previously_received_quantity: int | None = None
    observed_quantity: int | None = None
    outstanding_quantity: int | None = None
    status: Literal["MATCH", "PARTIAL_DELIVERY", "MISMATCH", "CONFLICT", "ABSTAINED"]
    explanation: str
    limitations: list[str] = Field(default_factory=list)


class ScheduleImpactResult(BaseModel):
    """Downstream schedule dependency exposure analysis."""

    associated_activities: list[str] = Field(default_factory=list)
    directly_affected: list[str] = Field(default_factory=list)
    transitively_exposed: list[str] = Field(default_factory=list)
    completed_activities: list[str] = Field(default_factory=list)
    unresolved_prerequisites: list[str] = Field(default_factory=list)
    dependency_paths: list[list[str]] = Field(default_factory=list)
    exact_delay_calculable: bool = False
    explanation: str


class CounterfactualResult(BaseModel):
    """Hypothetical assessment using deterministic re-evaluation (no record mutation)."""

    proposed_action: str
    assumptions: list[str] = Field(default_factory=list)
    potentially_resolved_findings: list[str] = Field(default_factory=list)
    remaining_unresolved_findings: list[str] = Field(default_factory=list)
    potentially_affected_dependencies: list[str] = Field(default_factory=list)
    required_human_verification: str
    limitations: list[str] = Field(default_factory=list)


class StructuredExplanation(BaseModel):
    """Deterministic evidence-grounded explanation separating observation, record, and gap."""

    what_observed: str
    what_records_require: str
    what_differs: str
    why_it_matters: str
    what_remains_uncertain: str
    recommended_action: str


class InspectionRequest(SchemaBase):
    """Input payload to initiate an equipment inspection."""

    project_id: str
    observation_ids: list[str] = Field(default_factory=list)
    intent: InspectionIntent = InspectionIntent.INSTALLATION_CHECK
    asset_tag_hint: str | None = None
    location_marker: str | None = None
    notes: str | None = None


class InspectionResult(SchemaBase):
    """Structured output of an ARGUS inspection."""

    inspection_id: str
    project_id: str
    intent: InspectionIntent = InspectionIntent.INSTALLATION_CHECK
    observation_ids: list[str] = Field(default_factory=list)
    matched_asset: EntityMatch | None = None
    candidate_matches: list[EntityMatch] = Field(default_factory=list)
    status: InspectionStatus
    installation_approved: bool = False
    safety_disclaimer: str = (
        "Record verification only. Not an engineering, structural, electrical, or safety approval."
    )
    entity_resolution: EntityResolutionResult | None = None
    document_authority: DocumentAuthorityResult | None = None
    spec_checks: list[SpecVerificationCheck] = Field(default_factory=list)
    spatial_verification: SpatialVerificationResult | None = None
    temporal_verification: TemporalVerificationResult | None = None
    delivery_reconciliation: DeliveryReconciliationResult | None = None
    schedule_impact: ScheduleImpactResult | None = None
    observed_attributes: list[ExtractedAttribute] = Field(default_factory=list)
    expected_attributes: dict[str, Any] = Field(default_factory=dict)
    findings: list[InspectionFinding] = Field(default_factory=list)
    unresolved_findings: list[InspectionFinding] = Field(default_factory=list)
    evidence_references: list[EvidenceReference] = Field(default_factory=list)
    confidence_assessment: ConfidenceAssessment
    missing_information: list[EvidenceRequest] = Field(default_factory=list)
    explanation: StructuredExplanation | None = None
    recommended_action: str
    human_review_required: bool = True
    potentially_affected_activities: list[str] = Field(default_factory=list)
    runtime_metadata: RuntimeMetadata = Field(default_factory=RuntimeMetadata)
    result_version: int = 1


class AuditEvent(SchemaBase):
    """Immutable audit trail entry for inspection state transitions."""

    event_id: str
    inspection_id: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    actor: str
    event_type: str
    from_status: InspectionStatus | None = None
    to_status: InspectionStatus | None = None
    details: dict[str, Any] = Field(default_factory=dict)
