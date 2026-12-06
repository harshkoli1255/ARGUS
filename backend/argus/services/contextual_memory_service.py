"""Project-scoped contextual memory derived from persisted observations and inspections."""

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from argus.models.tables import InspectionRow, ObservationRow
from argus.perception.normalization import normalize_identifier
from argus.schemas.inspection import InspectionResult, PerceptionResult
from argus.services.context_service import ProjectContextService


class ContextualMemoryService:
    """Queries historical observations and inspections for an equipment asset."""

    def __init__(
        self,
        session_factory: sessionmaker[Session],
        context_service: ProjectContextService,
    ) -> None:
        self._session_factory = session_factory
        self._context_service = context_service

    def get_asset_history(self, project_id: str, asset_id_or_tag: str) -> dict:
        """Return chronological observation & inspection history for an asset."""
        eq = self._context_service.get_equipment(project_id, asset_id_or_tag)
        asset = eq["asset"]
        tag_norm = normalize_identifier(asset["tag_number"])
        asset_id = asset["asset_id"]

        obs_timeline: list[dict] = []
        insp_timeline: list[dict] = []
        locations_observed: list[str] = []
        unresolved: list[str] = []

        with self._session_factory() as session:
            obs_rows = session.scalars(
                select(ObservationRow)
                .where(ObservationRow.project_id == project_id)
                .order_by(ObservationRow.created_at.asc())
            ).all()
            for r in obs_rows:
                obs = PerceptionResult.model_validate_json(r.result_json)
                obs_tag = normalize_identifier(str(obs.normalized_attributes.get("asset_tag") or ""))
                hint_tag = normalize_identifier(str(obs.normalized_attributes.get("asset_tag_hint") or ""))
                if tag_norm in (obs_tag, hint_tag):
                    loc = obs.normalized_attributes.get("location_marker")
                    if loc:
                        locations_observed.append(str(loc))
                    obs_timeline.append(
                        {
                            "observation_id": obs.observation_id,
                            "created_at": obs.created_at.isoformat(),
                            "location_marker": loc,
                            "degraded_mode": obs.degraded_mode,
                            "image_count": len(obs.images),
                        }
                    )

            insp_rows = session.scalars(
                select(InspectionRow)
                .where(InspectionRow.project_id == project_id)
                .order_by(InspectionRow.created_at.asc())
            ).all()
            for r in insp_rows:
                if not r.payload_json or r.payload_json == "{}":
                    continue
                insp = InspectionResult.model_validate_json(r.payload_json)
                if insp.matched_asset and insp.matched_asset.asset_id == asset_id:
                    for u in insp.unresolved_findings:
                        unresolved.append(u.summary)
                    insp_timeline.append(
                        {
                            "inspection_id": insp.inspection_id,
                            "created_at": r.created_at.isoformat(),
                            "status": insp.status.value,
                            "result_version": insp.result_version,
                            "finding_count": len(insp.findings),
                            "observed_location": (
                                insp.spatial_verification.observed_location_id
                                if insp.spatial_verification
                                else None
                            ),
                        }
                    )

        latest_obs = obs_timeline[-1] if obs_timeline else None
        return {
            "project_id": project_id,
            "asset_id": asset_id,
            "tag_number": asset["tag_number"],
            "planned_location_id": asset["planned_location_id"],
            "last_observed_at": latest_obs["created_at"] if latest_obs else None,
            "last_reported_location": latest_obs["location_marker"] if latest_obs else None,
            "distinct_locations_observed": list(dict.fromkeys(locations_observed)),
            "movement_between_observations": len(dict.fromkeys(locations_observed)) > 1,
            "unresolved_discrepancies": list(dict.fromkeys(unresolved)),
            "observation_timeline": obs_timeline,
            "inspection_timeline": insp_timeline,
            "note": "Last-known location is historical evidence, not guaranteed current physical location.",
        }
