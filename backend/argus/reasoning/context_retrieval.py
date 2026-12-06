"""Focused project-context retrieval for a resolved or candidate asset."""

from dataclasses import dataclass

from argus.schemas.domain import (
    DeliveryRecord,
    Document,
    EquipmentAsset,
    EquipmentSpecification,
    EvidenceRegistryEntry,
    ProjectContextBundle,
    PurchaseOrder,
    PurchaseOrderLine,
    ScheduleActivity,
    SiteLocation,
)


@dataclass
class FocusedAssetContext:
    """Minimal, inspectable project context slice for a single inspection."""

    project_id: str
    asset: EquipmentAsset | None
    planned_location: SiteLocation | None
    last_known_location: SiteLocation | None
    specification: EquipmentSpecification | None
    purchase_order: PurchaseOrder | None
    po_line: PurchaseOrderLine | None
    deliveries: list[DeliveryRecord]
    documents: list[Document]
    schedule_activities: list[ScheduleActivity]
    evidence_entries: list[EvidenceRegistryEntry]


def retrieve_focused_context(
    bundle: ProjectContextBundle,
    asset: EquipmentAsset | None,
) -> FocusedAssetContext:
    """Retrieve only the records relevant to the given asset within its project."""
    if asset is None:
        return FocusedAssetContext(
            project_id=bundle.project.project_id,
            asset=None,
            planned_location=None,
            last_known_location=None,
            specification=None,
            purchase_order=None,
            po_line=None,
            deliveries=[],
            documents=bundle.documents,
            schedule_activities=[],
            evidence_entries=[],
        )

    planned_loc = next((loc for loc in bundle.locations if loc.location_id == asset.planned_location_id), None)
    last_loc = (
        next((loc for loc in bundle.locations if loc.location_id == asset.last_known_location_id), None)
        if asset.last_known_location_id
        else None
    )
    spec = next((s for s in bundle.specifications if s.spec_id == asset.spec_id), None)

    po_found: PurchaseOrder | None = None
    line_found: PurchaseOrderLine | None = None
    for po in bundle.purchase_orders:
        for ln in po.lines:
            if ln.line_id == asset.po_line_id:
                po_found = po
                line_found = ln
                break
        if line_found:
            break

    deliveries = [d for d in bundle.deliveries if d.po_line_id == asset.po_line_id]
    activities = [a for a in bundle.schedule_activities if asset.asset_id in a.asset_ids]

    relevant_keys = {asset.asset_id, asset.po_line_id, asset.spec_id}
    relevant_keys.update(d.delivery_id for d in deliveries)
    relevant_keys.update(a.activity_id for a in activities)
    ev_entries = [
        ev
        for ev in bundle.evidence_registry
        if ev.record_key in relevant_keys
        or (ev.record_key and any(k in ev.record_key for k in relevant_keys))
    ]

    return FocusedAssetContext(
        project_id=bundle.project.project_id,
        asset=asset,
        planned_location=planned_loc,
        last_known_location=last_loc,
        specification=spec,
        purchase_order=po_found,
        po_line=line_found,
        deliveries=deliveries,
        documents=bundle.documents,
        schedule_activities=activities,
        evidence_entries=ev_entries,
    )
