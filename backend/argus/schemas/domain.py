"""Construction domain data contracts."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class SchemaBase(BaseModel):
    """Base schema with explicit contract versioning."""

    schema_version: str = Field(default="1.0.0", description="Semantic version of this schema.")


class Project(SchemaBase):
    """Construction project metadata."""

    project_id: str
    name: str
    facility_type: str
    location_summary: str
    is_synthetic: bool = True
    provenance_note: str


class SiteLocation(SchemaBase):
    """Spatial hierarchy node for a construction site."""

    location_id: str
    project_id: str
    building: str
    floor: str
    room: str
    zone: str | None = None
    marker_code: str | None = None
    location_type: str = "zone"
    parent_location_id: str | None = None
    adjacent_location_ids: list[str] = Field(default_factory=list)


class EquipmentAsset(SchemaBase):
    """Tracked construction equipment asset."""

    asset_id: str
    project_id: str
    tag_number: str
    name: str
    category: str
    manufacturer: str
    model_number: str
    serial_number: str | None = None
    planned_location_id: str
    last_known_location_id: str | None = None
    spec_id: str
    po_line_id: str
    status: str = "PROCURED"
    attributes: dict[str, Any] = Field(default_factory=dict)
    is_synthetic: bool = True


class PurchaseOrderLine(SchemaBase):
    """Line item within a purchase order."""

    line_id: str
    po_id: str
    item_description: str
    expected_model_number: str
    ordered_quantity: int = Field(ge=1)
    unit: str = "each"


class PurchaseOrder(SchemaBase):
    """Purchase order record."""

    po_id: str
    project_id: str
    po_number: str
    vendor_name: str
    issued_date: str
    status: str
    lines: list[PurchaseOrderLine] = Field(default_factory=list)
    is_synthetic: bool = True


class EquipmentSpecification(SchemaBase):
    """Approved technical specification for an equipment category/asset."""

    spec_id: str
    project_id: str
    title: str
    revision: str
    approved_date: str
    attributes: dict[str, Any] = Field(default_factory=dict)
    is_synthetic: bool = True


class DocumentRevision(SchemaBase):
    """Single revision entry for a controlled project document."""

    revision: str
    issued_date: str
    status: str
    summary: str
    content_hash: str


class Document(SchemaBase):
    """Controlled construction document (drawing, submittal, spec)."""

    document_id: str
    project_id: str
    doc_number: str
    title: str
    doc_type: str
    current_revision: str
    revisions: list[DocumentRevision] = Field(default_factory=list)
    is_synthetic: bool = True


class DeliveryRecord(SchemaBase):
    """Gate or warehouse delivery receipt."""

    delivery_id: str
    project_id: str
    po_id: str
    po_line_id: str
    received_quantity: int = Field(ge=0)
    received_at: datetime
    received_location_id: str
    condition_notes: str | None = None
    is_synthetic: bool = True


class ScheduleActivity(SchemaBase):
    """Construction schedule activity with explicit dependencies."""

    activity_id: str
    project_id: str
    name: str
    location_id: str
    asset_ids: list[str] = Field(default_factory=list)
    predecessor_ids: list[str] = Field(default_factory=list)
    successor_ids: list[str] = Field(default_factory=list)
    planned_start: str
    planned_end: str
    status: str


class EvidenceRegistryEntry(SchemaBase):
    """Canonical-to-source-file mapping for grounded evidence resolution."""

    source_id: str
    document_id: str
    document_type: str
    relative_path: str
    page_number: int | None = Field(default=None, ge=1)
    record_key: str | None = None
    excerpt: str
    document_revision: str | None = None
    timestamp: str | None = None
    content_hash: str
    classification: str = "synthetic"


class ProjectContextBundle(SchemaBase):
    """Aggregated project context returned by a ProjectContextProvider."""

    project: Project
    locations: list[SiteLocation] = Field(default_factory=list)
    assets: list[EquipmentAsset] = Field(default_factory=list)
    purchase_orders: list[PurchaseOrder] = Field(default_factory=list)
    specifications: list[EquipmentSpecification] = Field(default_factory=list)
    documents: list[Document] = Field(default_factory=list)
    deliveries: list[DeliveryRecord] = Field(default_factory=list)
    schedule_activities: list[ScheduleActivity] = Field(default_factory=list)
    evidence_registry: list[EvidenceRegistryEntry] = Field(default_factory=list)
