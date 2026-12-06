"""Validation of ingested project bundles, referential integrity, and schedule DAGs."""

from datetime import date
from pathlib import Path
from typing import Any

from argus.evidence.graph import ConstructionEvidenceGraph
from argus.evidence.registry import EvidenceRegistry
from argus.schemas.domain import ProjectContextBundle


def validate_project_bundle(
    bundle: ProjectContextBundle,
    project_dir: Path | None = None,
) -> dict[str, Any]:
    """Validate uniqueness, foreign keys, dates, schedule cycles, and evidence files."""
    errors: list[str] = []
    pid = bundle.project.project_id

    def check_unique(items: list[Any], attr: str, label: str) -> set[str]:
        seen: set[str] = set()
        for item in items:
            val = getattr(item, attr)
            if val in seen:
                errors.append(f"Duplicate {label} identifier: {val}")
            seen.add(val)
        return seen

    loc_ids = check_unique(bundle.locations, "location_id", "location")
    asset_ids = check_unique(bundle.assets, "asset_id", "asset")
    spec_ids = check_unique(bundle.specifications, "spec_id", "specification")
    po_ids = check_unique(bundle.purchase_orders, "po_id", "purchase_order")
    po_line_ids = {line.line_id for po in bundle.purchase_orders for line in po.lines}
    act_ids = check_unique(bundle.schedule_activities, "activity_id", "schedule_activity")
    check_unique(bundle.documents, "document_id", "document")

    for asset in bundle.assets:
        if asset.project_id != pid:
            errors.append(f"Asset {asset.asset_id} has mismatched project_id {asset.project_id}")
        if asset.planned_location_id not in loc_ids:
            errors.append(f"Asset {asset.asset_id} references missing planned_location_id {asset.planned_location_id}")
        if asset.spec_id not in spec_ids:
            errors.append(f"Asset {asset.asset_id} references missing spec_id {asset.spec_id}")
        if asset.po_line_id not in po_line_ids:
            errors.append(f"Asset {asset.asset_id} references missing po_line_id {asset.po_line_id}")

    for delivery in bundle.deliveries:
        if delivery.po_id not in po_ids or delivery.po_line_id not in po_line_ids:
            errors.append(f"Delivery {delivery.delivery_id} references missing PO/line")
        if delivery.received_location_id not in loc_ids:
            errors.append(f"Delivery {delivery.delivery_id} references missing location {delivery.received_location_id}")

    for act in bundle.schedule_activities:
        try:
            date.fromisoformat(act.planned_start)
            date.fromisoformat(act.planned_end)
        except ValueError:
            errors.append(f"Activity {act.activity_id} has invalid ISO date")
        for aid in act.asset_ids:
            if aid not in asset_ids:
                errors.append(f"Activity {act.activity_id} references missing asset {aid}")
        for pred in act.predecessor_ids:
            if pred not in act_ids:
                errors.append(f"Activity {act.activity_id} references missing predecessor {pred}")

    graph = ConstructionEvidenceGraph.from_bundle(bundle)
    integrity = graph.validate_integrity()
    if not integrity["valid"]:
        errors.append(f"Graph integrity failed: {integrity}")

    if project_dir is not None and bundle.evidence_registry:
        registry = EvidenceRegistry(project_dir, bundle.evidence_registry)
        for entry in bundle.evidence_registry[:20]:
            try:
                resolved = registry.resolve_evidence(entry.source_id)
                if not resolved["hash_verified"]:
                    errors.append(f"Hash mismatch for evidence {entry.source_id}")
            except Exception as exc:  # noqa: BLE001
                errors.append(f"Evidence resolution failed for {entry.source_id}: {exc}")

    return {
        "project_id": pid,
        "valid": len(errors) == 0,
        "error_count": len(errors),
        "errors": errors,
        "graph_summary": graph.summary(),
    }
