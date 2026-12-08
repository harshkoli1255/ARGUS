export interface ReadinessResponse {
  status: string;
  database: { connected: boolean; dialect?: string };
  context_provider: { name: string; projects_loaded: number };
  perception_capabilities?: {
    local_ocr: { available: boolean; provider: string };
    qr_decoder: { available: boolean; provider: string };
    degraded_local_mode: boolean;
  };
  model_provider: {
    provider_name: string;
    model_name: string;
    configured: boolean;
    reason: string;
    live_tested?: boolean;
  };
  mcp_server: {
    module: string;
    transport: string;
    implemented_tools: string[];
  };
}

export interface ProjectSummary {
  project_id: string;
  name: string;
  facility_type: string;
  location_summary?: string;
  is_synthetic: boolean;
  provenance_note: string;
}

export interface SiteLocation {
  location_id: string;
  project_id: string;
  building: string;
  floor: string;
  room: string;
  zone: string | null;
  marker_code: string | null;
  location_type: string;
  adjacent_location_ids?: string[];
}

export interface EquipmentAsset {
  asset_id: string;
  project_id: string;
  tag_number: string;
  name: string;
  category: string;
  manufacturer: string;
  model_number: string;
  serial_number: string | null;
  planned_location_id: string;
  last_known_location_id: string | null;
  spec_id: string;
  po_line_id: string;
  status: string;
  attributes: Record<string, unknown>;
}

export interface PurchaseOrder {
  po_id: string;
  po_number: string;
  vendor_name: string;
  issued_date: string;
  status: string;
  lines: Array<{
    line_id: string;
    item_description: string;
    expected_model_number: string;
    ordered_quantity: number;
    unit: string;
  }>;
}

export interface EquipmentSpecification {
  spec_id: string;
  title: string;
  revision: string;
  approved_date: string;
  attributes: Record<string, unknown>;
}

export interface DocumentItem {
  document_id: string;
  doc_number: string;
  title: string;
  doc_type: string;
  current_revision: string;
  revisions: Array<{
    revision: string;
    issued_date: string;
    status: string;
    summary: string;
    content_hash: string;
  }>;
}

export interface DeliveryRecord {
  delivery_id: string;
  po_id: string;
  po_line_id: string;
  received_quantity: number;
  received_at: string;
  received_location_id: string;
  condition_notes: string | null;
}

export interface ScheduleActivity {
  activity_id: string;
  name: string;
  location_id: string;
  asset_ids: string[];
  predecessor_ids: string[];
  successor_ids: string[];
  planned_start: string;
  planned_end: string;
  status: string;
}

export interface EvidenceRegistryEntry {
  source_id: string;
  document_id: string;
  document_type: string;
  relative_path: string;
  page_number: number | null;
  record_key: string | null;
  excerpt: string;
  document_revision: string | null;
  content_hash: string;
  classification: string;
}

export interface ProjectContextBundle {
  project: ProjectSummary;
  assets: EquipmentAsset[];
  locations: SiteLocation[];
  purchase_orders: PurchaseOrder[];
  specifications: EquipmentSpecification[];
  documents: DocumentItem[];
  deliveries: DeliveryRecord[];
  schedule_activities: ScheduleActivity[];
  evidence_registry: EvidenceRegistryEntry[];
}

export interface DatasetManifest {
  dataset_version: string;
  generation_seed: number;
  synthetic_classification: string;
  file_count: number;
  projects: Record<string, Record<string, number>>;
}

export interface EvidenceReference {
  source_id: string;
  source_type: string;
  document_name: string;
  page_number?: number | null;
  record_identifier?: string | null;
  excerpt: string;
  document_revision?: string | null;
  provenance: string;
  content_hash?: string | null;
}

export interface PerceptionResult {
  observation_id: string;
  project_id: string;
  created_at: string;
  perception_status: string;
  model_availability: string;
  degraded_mode: boolean;
  processing_duration_ms: number;
  images: Array<{
    image_id: string;
    relative_path: string;
    mime_type: string;
    width: number;
    height: number;
    content_hash: string;
    metadata_stripped: boolean;
    server_received_at: string;
  }>;
  quality_reports: Array<{
    image_id: string;
    width: number;
    height: number;
    overall_quality: string;
    blur_laplacian_var: number;
    mean_brightness: number;
    limitations: string[];
    suggested_actions: string[];
  }>;
  ocr_results: Array<{
    image_id: string;
    provider_available: boolean;
    raw_text: string;
    word_count: number;
    heuristic_mean_confidence: number | null;
  }>;
  decoded_markers: Array<{
    marker_id: string;
    image_id: string;
    marker_role: string;
    identifier_in_payload: string | null;
    validation_status: string;
    bounding_box?: { x: number; y: number; w: number; h: number } | null;
  }>;
  fused_attributes: Array<{
    name: string;
    raw_value: unknown;
    normalized_value: unknown;
    unit: string | null;
    evidence_state: string;
    extraction_methods: string[];
    source_image_ids: string[];
  }>;
  conflicts: Array<{
    conflict_id: string;
    attribute_name: string;
    summary: string;
    severity: string;
  }>;
  evidence_references: EvidenceReference[];
  evidence_requests: Array<{
    request_id: string;
    missing_field: string;
    prompt_for_user: string;
    reason: string;
    priority: string;
  }>;
  confidence_assessment: {
    heuristic_score: number;
    is_calibrated: boolean;
    calibration_note: string;
    factors: Record<string, number>;
  };
}

export interface InspectionResult {
  inspection_id: string;
  project_id: string;
  intent: string;
  observation_ids: string[];
  status: string;
  installation_approved: boolean;
  safety_disclaimer: string;
  human_review_required: boolean;
  recommended_action: string;
  result_version: number;
  matched_asset: { asset_id: string; tag_number: string; match_score: number } | null;
  candidate_matches: Array<{
    asset_id: string;
    tag_number: string;
    match_score: number;
    match_reasons: string[];
    ambiguous: boolean;
  }>;
  confidence_assessment: {
    heuristic_score: number;
    is_calibrated: boolean;
    calibration_note: string;
    factors: Record<string, number>;
  };
  document_authority?: {
    selected_document_id: string | null;
    selected_revision: string | null;
    selection_rationale: string;
    superseded_revisions: string[];
    excluded_drafts: string[];
    conflicts: string[];
  };
  spatial_verification?: {
    planned_location_id: string | null;
    observed_location_id: string | null;
    location_association: string;
    status: string;
    mismatch_level: string;
    explanation: string;
    limitations: string[];
  };
  spec_checks: Array<{
    attribute: string;
    expected_value: unknown;
    observed_value: unknown;
    expected_unit?: string | null;
    observed_unit?: string | null;
    status: string;
    explanation: string;
    expected_evidence?: EvidenceReference | null;
    observed_evidence?: EvidenceReference | null;
  }>;
  findings: Array<{
    finding_id: string;
    category: string;
    severity: string;
    summary: string;
    observed_value: unknown;
    expected_value: unknown;
    recommended_action: string;
    evidence_refs: EvidenceReference[];
  }>;
  unresolved_findings: Array<{
    finding_id: string;
    category: string;
    summary: string;
  }>;
  missing_information: Array<{
    request_id: string;
    missing_field: string;
    prompt_for_user: string;
    reason: string;
    priority: string;
  }>;
  evidence_references: EvidenceReference[];
  schedule_impact?: {
    associated_activities: string[];
    directly_affected: string[];
    transitively_exposed: string[];
    completed_activities: string[];
    unresolved_prerequisites: string[];
    dependency_paths: string[][];
    exact_delay_calculable: boolean;
    explanation: string;
  };
  potentially_affected_activities: string[];
  explanation?: {
    what_observed: string;
    what_records_require: string;
    what_differs: string;
    why_it_matters: string;
    what_remains_uncertain: string;
  };
}

export interface AgentRunRecord {
  run_id: string;
  project_id: string;
  inspection_id: string | null;
  intent: string;
  objective: string;
  state: string;
  observation_ids: string[];
  known_facts: Record<string, unknown>;
  unresolved_facts: string[];
  tool_history: Array<{
    step_id: string;
    tool_name: string;
    started_at: string;
    ended_at: string;
    duration_ms: number;
    input_summary: Record<string, unknown>;
    output_summary: Record<string, unknown>;
    status: string;
    evidence_ids: string[];
    from_state: string;
    to_state: string;
    policy_reason: string;
    error_details?: string | null;
  }>;
  pending_evidence_requests: Array<{
    request_id: string;
    missing_field: string;
    prompt_for_user: string;
    reason: string;
    priority: string;
  }>;
  budget_used: {
    tool_calls: number;
    evidence_cycles: number;
    elapsed_ms: number;
    total_tokens: number;
    estimated_cost_usd: number;
    cache_hits: number;
  };
  result_versions: number[];
  inspection_result: InspectionResult | null;
  recommended_actions: Array<{
    action_id: string;
    description: string;
    related_findings: string[];
    priority: number;
    prerequisite_actions: string[];
    required_evidence: string[];
    suggested_role: string;
    human_approval_required: boolean;
    potentially_resolved_findings: string[];
    remaining_uncertainty: string;
  }>;
  created_at: string;
  updated_at: string;
  failure_details?: string | null;
}

export interface ReviewQueueItem {
  review_id: string;
  project_id: string;
  inspection_id: string;
  run_id: string | null;
  status: string;
  reason_needed: string;
  related_findings: string[];
  evidence_references: EvidenceReference[];
  current_uncertainty: string;
  available_actions: string[];
  resolution_notes: string | null;
  engineering_clearance_granted: boolean;
  audit_history: Array<Record<string, unknown>>;
  created_at: string;
  updated_at: string;
}

export interface CounterfactualResult {
  proposed_action: string;
  assumptions: string[];
  potentially_resolved_findings: string[];
  remaining_unresolved_findings: string[];
  potentially_affected_dependencies: string[];
  required_human_verification: string;
  limitations: string[];
}
