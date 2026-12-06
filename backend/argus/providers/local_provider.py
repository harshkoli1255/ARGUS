"""Local JSON fixture implementation of ProjectContextProvider."""

import json
from pathlib import Path

from argus.evidence.registry import EvidenceRegistry
from argus.providers.base import ProjectContextProvider, ProjectNotFoundError
from argus.schemas.domain import Project, ProjectContextBundle


class LocalProjectContextProvider(ProjectContextProvider):
    """Loads synthetic or local project records from structured JSON files."""

    def __init__(self, data_dir: Path) -> None:
        self._data_dir = Path(data_dir)
        self._bundles: dict[str, ProjectContextBundle] = {}
        self._project_dirs: dict[str, Path] = {}
        self._registries: dict[str, EvidenceRegistry] = {}
        self._load_fixtures()

    @property
    def provider_name(self) -> str:
        return "local_json_fixture"

    def _load_fixtures(self) -> None:
        if not self._data_dir.exists():
            return
        candidate_files = []
        direct_file = self._data_dir / "project_context.json"
        if direct_file.is_file():
            candidate_files.append(direct_file)
        else:
            candidate_files.extend(sorted(self._data_dir.glob("*/project_context.json")))

        for file_path in candidate_files:
            raw = json.loads(file_path.read_text(encoding="utf-8"))
            bundle = ProjectContextBundle.model_validate(raw)
            pid = bundle.project.project_id
            self._bundles[pid] = bundle
            self._project_dirs[pid] = file_path.parent
            self._registries[pid] = EvidenceRegistry(file_path.parent, bundle.evidence_registry)

    def list_projects(self) -> list[Project]:
        return [bundle.project for bundle in self._bundles.values()]

    def get_project_dir(self, project_id: str) -> Path:
        """Return the root directory for a loaded project."""
        if project_id not in self._project_dirs:
            raise ProjectNotFoundError(f"Project '{project_id}' not found in local fixtures.")
        return self._project_dirs[project_id]

    def get_evidence_registry(self, project_id: str) -> EvidenceRegistry:
        """Return the EvidenceRegistry for a loaded project."""
        if project_id not in self._registries:
            raise ProjectNotFoundError(f"Project '{project_id}' not found in local fixtures.")
        return self._registries[project_id]

    def get_project_context(
        self,
        project_id: str,
        asset_tag: str | None = None,
        location_code: str | None = None,
    ) -> ProjectContextBundle:
        bundle = self._bundles.get(project_id)
        if bundle is None:
            raise ProjectNotFoundError(f"Project '{project_id}' not found in local fixtures.")

        if not asset_tag and not location_code:
            return bundle

        tag_norm = asset_tag.strip().lower() if asset_tag else None
        loc_norm = location_code.strip().lower() if location_code else None

        locations = [
            loc
            for loc in bundle.locations
            if not loc_norm
            or loc.location_id.lower() == loc_norm
            or (loc.marker_code and loc.marker_code.lower() == loc_norm)
        ]
        matched_loc_ids = {loc.location_id for loc in locations}

        assets = [
            asset
            for asset in bundle.assets
            if (not tag_norm or asset.tag_number.lower() == tag_norm)
            and (
                not loc_norm
                or asset.planned_location_id in matched_loc_ids
                or asset.last_known_location_id in matched_loc_ids
            )
        ]
        matched_asset_ids = {a.asset_id for a in assets}
        matched_spec_ids = {a.spec_id for a in assets}
        matched_po_line_ids = {a.po_line_id for a in assets}

        specs = [s for s in bundle.specifications if not assets or s.spec_id in matched_spec_ids]
        pos = [
            po
            for po in bundle.purchase_orders
            if not assets or any(line.line_id in matched_po_line_ids for line in po.lines)
        ]
        deliveries = [
            d for d in bundle.deliveries if not assets or d.po_line_id in matched_po_line_ids
        ]
        activities = [
            act
            for act in bundle.schedule_activities
            if (not matched_asset_ids or any(aid in matched_asset_ids for aid in act.asset_ids))
            and (not loc_norm or act.location_id in matched_loc_ids)
        ]

        return ProjectContextBundle(
            project=bundle.project,
            locations=locations,
            assets=assets,
            purchase_orders=pos,
            specifications=specs,
            documents=bundle.documents,
            deliveries=deliveries,
            schedule_activities=activities,
            evidence_registry=bundle.evidence_registry,
        )
