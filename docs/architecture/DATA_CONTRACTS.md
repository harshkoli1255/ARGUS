# Data Contracts — ARGUS Core Schemas

All data contracts are implemented as versioned **Pydantic v2** models in `backend/argus/schemas/` (`schema_version: str = "1.0.0"`).

## 1. Domain & Context Entities (`backend/argus/schemas/domain.py`)
- `Project`: Top-level synthetic or authorized project metadata (`project_id`, `name`, `facility_type`, `is_synthetic`, `provenance_note`).
- `SiteLocation`: Hierarchical spatial unit (`location_id`, `project_id`, `building`, `floor`, `room`, `zone`, `marker_code`).
- `EquipmentAsset`: Expected equipment item (`asset_id`, `project_id`, `tag_number`, `name`, `category`, `manufacturer`, `model_number`, `serial_number`, `planned_location_id`, `last_known_location_id`, `spec_id`, `po_line_id`, `is_synthetic`).
- `PurchaseOrder` & `PurchaseOrderLine`: Procurement records (`po_id`, `po_number`, `vendor_name`, `line_id`, `item_description`, `ordered_quantity`, `unit`, `expected_model_number`).
- `EquipmentSpecification`: Approved technical requirements (`spec_id`, `project_id`, `title`, `revision`, `approved_date`, `attributes: dict[str, Any]`).
- `Document` & `DocumentRevision`: Controlled project documents (`document_id`, `doc_number`, `title`, `doc_type`, `current_revision`, `revisions: list[DocumentRevision]`, `content_hash`).
- `DeliveryRecord`: Gate/warehouse receipt (`delivery_id`, `project_id`, `po_id`, `po_line_id`, `received_quantity`, `received_at`, `received_location_id`, `condition_notes`).
- `ScheduleActivity`: Construction schedule task (`activity_id`, `project_id`, `name`, `location_id`, `asset_ids`, `predecessor_ids`, `successor_ids`, `planned_start`, `planned_end`, `status`).

## 2. Observation & Evidence Contracts (`backend/argus/schemas/inspection.py`)
- `ExtractedAttribute`: Key-value observation extracted from photo/text/QR (`name`, `value`, `unit`, `raw_text`, `extraction_method`, `confidence_factor`).
- `PhysicalObservation`: Sanitized site observation (`observation_id`, `inspection_id`, `observed_at`, `modality`, `location_marker`, `observed_attributes`, `evidence_refs`, `metadata_stripped: bool`).
- `EvidenceReference`: Mandatory traceable citation for every finding:
  - `source_id`, `source_type` (`image` | `document` | `po_record` | `spec` | `schedule` | `delivery` | `qr_code` | `voice_transcript`)
  - `document_name`, `page_number`, `record_identifier` (CSV row / JSON record ID)
  - `excerpt`, `bounding_region` (`x, y, w, h` normalized), `timestamp`, `document_revision`, `provenance`, `content_hash`.

## 3. Inspection & Trust Contracts (`backend/argus/schemas/inspection.py`)
- `EntityMatch`: Candidate asset resolution (`asset_id`, `tag_number`, `match_score`, `match_reasons`, `ambiguous`).
- `InspectionStatus` (Enum):
  - `VERIFIED_AGAINST_RECORDS`: Observed attributes and location match current approved records. **Explicitly NOT an engineering or safety clearance.**
  - `MISMATCH_DETECTED`: Deterministic or contextual conflict found (wrong floor/room, wrong model, outdated drawing revision, unfulfilled prerequisite).
  - `NEEDS_MORE_EVIDENCE`: Insufficient or ambiguous evidence; inspection paused with specific `EvidenceRequest` items.
  - `HUMAN_REVIEW_REQUIRED`: Contradictory records, low confidence, or high-consequence decision requiring human sign-off.
  - `PROCESSING_FAILED`: Unrecoverable validation, provider, or system error.
- `InspectionFinding`: (`finding_id`, `category`, `severity`, `summary`, `observed_value`, `expected_value`, `evidence_refs: list[EvidenceReference]`, `recommended_action`).
- `ConfidenceAssessment`: (`heuristic_score: float`, `is_calibrated: bool = False`, `calibration_note`, `factors: dict[str, float]`).
- `EvidenceRequest`: (`request_id`, `missing_field`, `prompt_for_user`, `accepted_modalities`, `priority`).
- `InspectionRequest` & `InspectionResult`: Full request/response contract including `runtime_metadata` (model, latency_ms, input_tokens, output_tokens, estimated_cost_usd) and `human_review_required: bool`.
- `AuditEvent`: Immutable log entry (`event_id`, `inspection_id`, `timestamp`, `actor`, `event_type`, `from_status`, `to_status`, `details`).
