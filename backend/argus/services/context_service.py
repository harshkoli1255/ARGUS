"""Project context, evidence graph, and document retrieval service shared by HTTP and MCP."""

from typing import Any

from argus.evidence.graph import ConstructionEvidenceGraph
from argus.evidence.registry import UnsafePathError
from argus.providers.base import ProjectContextProvider
from argus.providers.local_provider import LocalProjectContextProvider
from argus.schemas.domain import (
    Document,
    EquipmentAsset,
    Project,
    ProjectContextBundle,
    SiteLocation,
)


class ProjectContextService:
    """Retrieves validated project context, graph relationships, and safe evidence."""

    def __init__(self, provider: ProjectContextProvider) -> None:
        self._provider = provider
        self._graphs: dict[str, ConstructionEvidenceGraph] = {}

    @property
    def provider_name(self) -> str:
        """Return the active context provider name."""
        return self._provider.provider_name

    def list_projects(self) -> list[Project]:
        """List all projects available through the provider."""
        return self._provider.list_projects()

    def get_context(
        self,
        project_id: str,
        asset_tag: str | None = None,
        location_code: str | None = None,
    ) -> ProjectContextBundle:
        """Retrieve filtered or full project context."""
        return self._provider.get_project_context(
            project_id=project_id,
            asset_tag=asset_tag,
            location_code=location_code,
        )

    def get_graph(self, project_id: str) -> ConstructionEvidenceGraph:
        """Build or return cached ConstructionEvidenceGraph for a project."""
        if project_id not in self._graphs:
            bundle = self._provider.get_project_context(project_id=project_id)
            self._graphs[project_id] = ConstructionEvidenceGraph.from_bundle(bundle)
        return self._graphs[project_id]

    def get_equipment(self, project_id: str, asset_id_or_tag: str) -> dict[str, Any]:
        """Return equipment details plus its dynamic evidence graph context."""
        bundle = self._provider.get_project_context(project_id=project_id)
        asset: EquipmentAsset | None = next(
            (a for a in bundle.assets if a.asset_id == asset_id_or_tag or a.tag_number == asset_id_or_tag),
            None,
        )
        if asset is None:
            raise KeyError(f"Asset '{asset_id_or_tag}' not found in project '{project_id}'.")
        graph_ctx = self.get_graph(project_id).get_asset_context(asset.asset_id)
        return {"asset": asset.model_dump(mode="json"), "graph_context": graph_ctx}

    def get_location(self, project_id: str, location_id_or_marker: str) -> dict[str, Any]:
        """Return location details plus planned and observed equipment."""
        bundle = self._provider.get_project_context(project_id=project_id)
        loc: SiteLocation | None = next(
            (
                loc_item
                for loc_item in bundle.locations
                if loc_item.location_id == location_id_or_marker
                or loc_item.marker_code == location_id_or_marker
            ),
            None,
        )
        if loc is None:
            raise KeyError(f"Location '{location_id_or_marker}' not found in project '{project_id}'.")
        graph_loc = self.get_graph(project_id).get_location_equipment(loc.location_id)
        return {"location": loc.model_dump(mode="json"), "graph_context": graph_loc}

    def get_document_revisions(self, project_id: str, document_id: str) -> dict[str, Any]:
        """Return revision history for a controlled document."""
        bundle = self._provider.get_project_context(project_id=project_id)
        doc: Document | None = next((d for d in bundle.documents if d.document_id == document_id), None)
        if doc is None:
            raise KeyError(f"Document '{document_id}' not found in project '{project_id}'.")
        return doc.model_dump(mode="json")

    def get_schedule_dependencies(self, project_id: str, activity_id: str) -> dict[str, Any]:
        """Return upstream and downstream schedule dependencies."""
        return self.get_graph(project_id).get_schedule_dependencies(activity_id)

    def resolve_evidence(self, project_id: str, source_id: str) -> dict[str, Any]:
        """Resolve an evidence reference safely to its underlying source file."""
        if not isinstance(self._provider, LocalProjectContextProvider):
            raise NotImplementedError("Evidence resolution requires LocalProjectContextProvider.")
        registry = self._provider.get_evidence_registry(project_id)
        return registry.resolve_evidence(source_id)

    def list_floorplans(self, project_id: str) -> list[str]:
        """List available SVG floor plan filenames for a project."""
        if not isinstance(self._provider, LocalProjectContextProvider):
            return []
        plans_dir = self._provider.get_project_dir(project_id) / "floorplans"
        if not plans_dir.is_dir():
            return []
        return sorted(p.name for p in plans_dir.glob("*.svg"))

    def read_floorplan_svg(self, project_id: str, filename: str) -> str:
        """Safely read an SVG floor plan file without path traversal."""
        if not isinstance(self._provider, LocalProjectContextProvider):
            raise FileNotFoundError("Floorplan storage unavailable.")
        proj_dir = self._provider.get_project_dir(project_id).resolve()
        candidate = (proj_dir / "floorplans" / filename).resolve()
        if not candidate.is_relative_to(proj_dir / "floorplans") or candidate.suffix.lower() != ".svg":
            raise UnsafePathError(f"Unsafe floorplan path: {filename}")
        if not candidate.is_file():
            raise FileNotFoundError(f"Floorplan '{filename}' not found.")
        return candidate.read_text(encoding="utf-8")
