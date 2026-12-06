"""Dynamic NetworkX Construction Evidence Graph."""

from typing import Any

import networkx as nx

from argus.schemas.domain import ProjectContextBundle


class ConstructionEvidenceGraph:
    """In-memory directed multigraph linking physical & digital construction entities."""

    def __init__(self, project_id: str) -> None:
        self.project_id = project_id
        self.graph: nx.MultiDiGraph = nx.MultiDiGraph()

    @classmethod
    def from_bundle(cls, bundle: ProjectContextBundle) -> "ConstructionEvidenceGraph":
        """Build graph nodes and relationships dynamically from a validated ProjectContextBundle."""
        g = cls(bundle.project.project_id)
        pid = bundle.project.project_id
        g.graph.add_node(pid, node_type="Project", label=bundle.project.name)

        for loc in bundle.locations:
            g.graph.add_node(
                loc.location_id,
                node_type="SiteLocation",
                floor=loc.floor,
                room=loc.room,
                zone=loc.zone,
                marker_code=loc.marker_code,
            )
            g.graph.add_edge(loc.location_id, pid, relation="BELONGS_TO_PROJECT")
            for adj in loc.adjacent_location_ids:
                g.graph.add_edge(loc.location_id, adj, relation="ADJACENT_TO")

        for spec in bundle.specifications:
            g.graph.add_node(
                spec.spec_id,
                node_type="EquipmentSpecification",
                title=spec.title,
                revision=spec.revision,
            )
            g.graph.add_edge(spec.spec_id, pid, relation="BELONGS_TO_PROJECT")

        for po in bundle.purchase_orders:
            g.graph.add_node(
                po.po_id,
                node_type="PurchaseOrder",
                po_number=po.po_number,
                vendor_name=po.vendor_name,
            )
            g.graph.add_edge(po.po_id, pid, relation="BELONGS_TO_PROJECT")
            for line in po.lines:
                g.graph.add_node(
                    line.line_id,
                    node_type="PurchaseOrderLine",
                    expected_model_number=line.expected_model_number,
                    ordered_quantity=line.ordered_quantity,
                )
                g.graph.add_edge(line.line_id, po.po_id, relation="ORDERED_UNDER")

        for asset in bundle.assets:
            g.graph.add_node(
                asset.asset_id,
                node_type="EquipmentAsset",
                tag_number=asset.tag_number,
                category=asset.category,
                model_number=asset.model_number,
            )
            g.graph.add_edge(asset.asset_id, pid, relation="BELONGS_TO_PROJECT")
            g.graph.add_edge(asset.asset_id, asset.po_line_id, relation="ORDERED_UNDER")
            g.graph.add_edge(asset.asset_id, asset.spec_id, relation="SPECIFIED_BY")
            g.graph.add_edge(asset.asset_id, asset.planned_location_id, relation="ASSIGNED_TO_LOCATION")
            if asset.last_known_location_id:
                g.graph.add_edge(
                    asset.asset_id, asset.last_known_location_id, relation="OBSERVED_AT_LOCATION"
                )

        for delivery in bundle.deliveries:
            g.graph.add_node(
                delivery.delivery_id,
                node_type="DeliveryRecord",
                received_quantity=delivery.received_quantity,
                received_at=delivery.received_at.isoformat(),
            )
            g.graph.add_edge(delivery.delivery_id, delivery.po_line_id, relation="DELIVERED_VIA")
            g.graph.add_edge(
                delivery.delivery_id, delivery.received_location_id, relation="OBSERVED_AT_LOCATION"
            )

        for doc in bundle.documents:
            g.graph.add_node(
                doc.document_id,
                node_type="Document",
                doc_number=doc.doc_number,
                current_revision=doc.current_revision,
            )
            g.graph.add_edge(doc.document_id, pid, relation="BELONGS_TO_PROJECT")
            prev_rev_node: str | None = None
            for rev in doc.revisions:
                rev_node = f"{doc.document_id}:{rev.revision}"
                g.graph.add_node(
                    rev_node,
                    node_type="DocumentRevision",
                    revision=rev.revision,
                    status=rev.status,
                )
                g.graph.add_edge(doc.document_id, rev_node, relation="DOCUMENTED_BY")
                if prev_rev_node is not None:
                    g.graph.add_edge(rev_node, prev_rev_node, relation="SUPERSEDES")
                prev_rev_node = rev_node

        for act in bundle.schedule_activities:
            g.graph.add_node(
                act.activity_id,
                node_type="ScheduleActivity",
                name=act.name,
                status=act.status,
            )
            g.graph.add_edge(act.activity_id, act.location_id, relation="ASSIGNED_TO_LOCATION")
            for asset_id in act.asset_ids:
                g.graph.add_edge(asset_id, act.activity_id, relation="REQUIRED_FOR_ACTIVITY")
            for pred_id in act.predecessor_ids:
                g.graph.add_edge(act.activity_id, pred_id, relation="DEPENDS_ON_ACTIVITY")

        for ev in bundle.evidence_registry:
            g.graph.add_node(
                ev.source_id,
                node_type="EvidenceReference",
                relative_path=ev.relative_path,
                record_key=ev.record_key,
            )
            if ev.record_key and ev.record_key in g.graph:
                g.graph.add_edge(ev.record_key, ev.source_id, relation="SUPPORTED_BY_EVIDENCE")

        return g

    def summary(self) -> dict[str, Any]:
        """Return node and edge counts grouped by type."""
        node_counts: dict[str, int] = {}
        for _, data in self.graph.nodes(data=True):
            ntype = data.get("node_type", "Unknown")
            node_counts[ntype] = node_counts.get(ntype, 0) + 1
        edge_counts: dict[str, int] = {}
        for _, _, data in self.graph.edges(data=True):
            rel = data.get("relation", "UNKNOWN")
            edge_counts[rel] = edge_counts.get(rel, 0) + 1
        return {
            "project_id": self.project_id,
            "total_nodes": self.graph.number_of_nodes(),
            "total_edges": self.graph.number_of_edges(),
            "node_counts": node_counts,
            "edge_counts": edge_counts,
        }

    def get_asset_context(self, asset_id_or_tag: str) -> dict[str, Any]:
        """Retrieve all direct graph neighbors and edges for an equipment asset."""
        target = asset_id_or_tag
        if target not in self.graph:
            for nid, data in self.graph.nodes(data=True):
                if data.get("node_type") == "EquipmentAsset" and data.get("tag_number") == asset_id_or_tag:
                    target = nid
                    break
        if target not in self.graph:
            raise KeyError(f"Asset '{asset_id_or_tag}' not found in evidence graph.")

        outgoing = [
            {"relation": d.get("relation"), "target": v, "target_data": dict(self.graph.nodes[v])}
            for _, v, d in self.graph.out_edges(target, data=True)
        ]
        incoming = [
            {"relation": d.get("relation"), "source": u, "source_data": dict(self.graph.nodes[u])}
            for u, _, d in self.graph.in_edges(target, data=True)
        ]
        return {
            "asset_id": target,
            "node_data": dict(self.graph.nodes[target]),
            "outgoing_relationships": outgoing,
            "incoming_relationships": incoming,
        }

    def get_location_equipment(self, location_id: str) -> dict[str, Any]:
        """Retrieve assets planned or observed at a SiteLocation."""
        if location_id not in self.graph:
            raise KeyError(f"Location '{location_id}' not found in evidence graph.")
        planned = []
        observed = []
        for u, _, d in self.graph.in_edges(location_id, data=True):
            if self.graph.nodes[u].get("node_type") == "EquipmentAsset":
                if d.get("relation") == "ASSIGNED_TO_LOCATION":
                    planned.append({"asset_id": u, **self.graph.nodes[u]})
                elif d.get("relation") == "OBSERVED_AT_LOCATION":
                    observed.append({"asset_id": u, **self.graph.nodes[u]})
        return {
            "location_id": location_id,
            "node_data": dict(self.graph.nodes[location_id]),
            "planned_equipment": planned,
            "last_observed_equipment": observed,
        }

    def get_schedule_dependencies(self, activity_id: str) -> dict[str, Any]:
        """Return upstream predecessors and downstream successors for a schedule activity."""
        if activity_id not in self.graph:
            raise KeyError(f"Schedule activity '{activity_id}' not found in evidence graph.")

        sched_subgraph = nx.DiGraph()
        for u, v, d in self.graph.edges(data=True):
            if d.get("relation") == "DEPENDS_ON_ACTIVITY":
                # Edge u -> v means u depends on v (v is predecessor of u)
                sched_subgraph.add_edge(v, u)

        ancestors = sorted(nx.ancestors(sched_subgraph, activity_id)) if activity_id in sched_subgraph else []
        descendants = sorted(nx.descendants(sched_subgraph, activity_id)) if activity_id in sched_subgraph else []
        return {
            "activity_id": activity_id,
            "node_data": dict(self.graph.nodes[activity_id]),
            "upstream_predecessors": ancestors,
            "downstream_affected_activities": descendants,
        }

    def validate_integrity(self) -> dict[str, Any]:
        """Detect orphaned nodes (nodes without node_type) and schedule dependency cycles."""
        orphaned_targets = [
            nid for nid, data in self.graph.nodes(data=True) if "node_type" not in data
        ]
        sched_graph = nx.DiGraph()
        for u, v, d in self.graph.edges(data=True):
            if d.get("relation") == "DEPENDS_ON_ACTIVITY":
                sched_graph.add_edge(v, u)
        cycles = list(nx.simple_cycles(sched_graph))
        return {
            "valid": len(orphaned_targets) == 0 and len(cycles) == 0,
            "orphaned_references": orphaned_targets,
            "schedule_cycles": cycles,
        }
