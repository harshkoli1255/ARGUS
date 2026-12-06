"""Intent-aware spatial verification engine."""

from datetime import UTC, datetime, timedelta

from argus.perception.normalization import normalize_identifier
from argus.reasoning.context_retrieval import FocusedAssetContext
from argus.schemas.domain import ProjectContextBundle, SiteLocation
from argus.schemas.inspection import (
    InspectionIntent,
    PerceptionResult,
    SpatialVerificationResult,
)


def _find_location(bundle: ProjectContextBundle, code: str | None) -> SiteLocation | None:
    if not code:
        return None
    norm = normalize_identifier(code)
    for loc in bundle.locations:
        if normalize_identifier(loc.location_id) == norm or (
            loc.marker_code and normalize_identifier(loc.marker_code) == norm
        ):
            return loc
    return None


def verify_spatial_context(
    bundle: ProjectContextBundle,
    ctx: FocusedAssetContext,
    observations: list[PerceptionResult],
    intent: InspectionIntent,
    user_location_marker: str | None = None,
    freshness_hours: int = 72,
) -> SpatialVerificationResult:
    """Verify observed location against planned location according to inspection intent."""
    planned_loc = ctx.planned_location
    planned_id = planned_loc.location_id if planned_loc else None

    # Check for cross-project or conflicting location markers in observations
    obs_markers: list[tuple[str, str, datetime]] = []
    for obs in observations:
        for qr in obs.decoded_markers:
            if qr.validation_status == "cross_project_mismatch":
                return SpatialVerificationResult(
                    intent=intent,
                    planned_location_id=planned_id,
                    observed_location_id=qr.identifier_in_payload,
                    location_association="same_observation",
                    status="CONFLICT",
                    mismatch_level="cross_project",
                    explanation=(
                        f"Location QR marker belongs to project '{qr.project_id_in_payload}', "
                        f"not '{bundle.project.project_id}'."
                    ),
                )
        for attr in obs.fused_attributes:
            if attr.name == "location_marker" and attr.raw_value is not None:
                if attr.conflict_reason:
                    return SpatialVerificationResult(
                        intent=intent,
                        planned_location_id=planned_id,
                        observed_location_id=str(attr.raw_value),
                        location_association="same_observation",
                        status="CONFLICT",
                        mismatch_level="zone",
                        explanation=f"Conflicting location markers observed: {attr.conflict_reason}",
                    )
                assoc = "user_associated" if attr.extraction_methods == ["user_input"] else "same_observation"
                obs_markers.append((str(attr.normalized_value or attr.raw_value), assoc, obs.created_at))

    if user_location_marker:
        # Explicit inspection-level location overrides prior user_input hints, or supplements missing marker
        if not obs_markers or obs_markers[-1][1] == "user_associated":
            obs_markers.append((user_location_marker, "user_associated", datetime.now(UTC)))

    if not obs_markers:
        return SpatialVerificationResult(
            intent=intent,
            planned_location_id=planned_id,
            observed_location_id=None,
            location_association="unknown",
            status="UNKNOWN",
            mismatch_level="none",
            explanation="No explicit location marker or user-reported location was provided.",
            limitations=["Equipment photo alone does not establish physical location."],
        )

    raw_loc, assoc, obs_time = obs_markers[-1]
    obs_loc = _find_location(bundle, raw_loc)
    obs_loc_id = obs_loc.location_id if obs_loc else raw_loc

    # Staleness check
    now = datetime.now(UTC)
    obs_time_utc = obs_time if obs_time.tzinfo else obs_time.replace(tzinfo=UTC)
    if (now - obs_time_utc) > timedelta(hours=freshness_hours):
        return SpatialVerificationResult(
            intent=intent,
            planned_location_id=planned_id,
            observed_location_id=obs_loc_id,
            location_association=assoc,  # type: ignore[arg-type]
            status="STALE",
            mismatch_level="none",
            explanation=f"Latest location observation is older than {freshness_hours} hours.",
        )

    # Storage / receiving intents allow staging/receiving zones without flagging installation mismatch
    if obs_loc and intent in (InspectionIntent.DELIVERY_RECEIVING, InspectionIntent.STORAGE_CHECK):
        if obs_loc.location_type in ("receiving", "storage", "staging"):
            return SpatialVerificationResult(
                intent=intent,
                planned_location_id=planned_id,
                observed_location_id=obs_loc.location_id,
                location_association=assoc,  # type: ignore[arg-type]
                status="STAGED_FOR_INTENT",
                mismatch_level="none",
                explanation=(
                    f"Equipment observed in {obs_loc.location_type} zone '{obs_loc.location_id}' "
                    f"(appropriate for {intent.value}; planned install zone is '{planned_id}')."
                ),
            )

    if planned_loc is None or obs_loc is None:
        if planned_id and normalize_identifier(obs_loc_id) == normalize_identifier(planned_id):
            return SpatialVerificationResult(
                intent=intent,
                planned_location_id=planned_id,
                observed_location_id=obs_loc_id,
                location_association=assoc,  # type: ignore[arg-type]
                status="MATCH",
                mismatch_level="none",
                explanation=f"Observed location '{obs_loc_id}' matches planned location '{planned_id}'.",
            )
        return SpatialVerificationResult(
            intent=intent,
            planned_location_id=planned_id,
            observed_location_id=obs_loc_id,
            location_association=assoc,  # type: ignore[arg-type]
            status="UNKNOWN",
            mismatch_level="none",
            explanation=f"Location '{obs_loc_id}' could not be resolved in project spatial hierarchy.",
        )

    if obs_loc.location_id == planned_loc.location_id:
        limitations = (
            ["Location was user-associated rather than captured in the same photo as the asset."]
            if assoc == "user_associated"
            else []
        )
        return SpatialVerificationResult(
            intent=intent,
            planned_location_id=planned_loc.location_id,
            observed_location_id=obs_loc.location_id,
            location_association=assoc,  # type: ignore[arg-type]
            status="MATCH",
            mismatch_level="none",
            explanation=f"Observed at planned installation zone '{planned_loc.location_id}' ({planned_loc.floor}, {planned_loc.room}).",
            limitations=limitations,
        )

    if obs_loc.floor != planned_loc.floor:
        level = "floor"
    elif obs_loc.room != planned_loc.room:
        level = "room"
    else:
        level = "zone"

    return SpatialVerificationResult(
        intent=intent,
        planned_location_id=planned_loc.location_id,
        observed_location_id=obs_loc.location_id,
        location_association=assoc,  # type: ignore[arg-type]
        status="MISMATCH",
        mismatch_level=level,  # type: ignore[arg-type]
        explanation=(
            f"Location mismatch ({level}): observed at '{obs_loc.location_id}' "
            f"({obs_loc.floor}, {obs_loc.room}), but planned for '{planned_loc.location_id}' "
            f"({planned_loc.floor}, {planned_loc.room})."
        ),
    )
