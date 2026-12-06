# Construction Evidence Graph (`backend/argus/evidence/graph.py`)

## 1. Implementation
Built on `networkx.MultiDiGraph`, `ConstructionEvidenceGraph.from_bundle()` derives all nodes and edges dynamically from a validated `ProjectContextBundle` (zero hardcoded asset IDs or scenario branches).

## 2. Node & Edge Schema
- **Nodes:** `Project`, `SiteLocation`, `EquipmentAsset`, `PurchaseOrder`, `PurchaseOrderLine`, `EquipmentSpecification`, `DeliveryRecord`, `Document`, `DocumentRevision`, `ScheduleActivity`, `EvidenceReference`.
- **Edges:** `BELONGS_TO_PROJECT`, `ADJACENT_TO`, `ORDERED_UNDER`, `SPECIFIED_BY`, `DELIVERED_VIA`, `ASSIGNED_TO_LOCATION`, `OBSERVED_AT_LOCATION`, `REQUIRED_FOR_ACTIVITY`, `DEPENDS_ON_ACTIVITY`, `DOCUMENTED_BY`, `SUPERSEDES`, `SUPPORTED_BY_EVIDENCE`.

## 3. Supported Queries & Integrity Checks
- `get_asset_context(asset_id_or_tag)`
- `get_location_equipment(location_id)` (separates planned vs. last-observed equipment)
- `get_schedule_dependencies(activity_id)` (upstream predecessors & downstream affected tasks)
- `validate_integrity()` (detects orphaned references and schedule dependency cycles via `nx.simple_cycles`)
