"""Temporal reasoning across observation timestamps and movement history."""

from datetime import UTC, datetime, timedelta

from argus.schemas.inspection import PerceptionResult, TemporalVerificationResult


def verify_temporal_context(
    observations: list[PerceptionResult],
    stale_threshold_hours: int = 72,
) -> TemporalVerificationResult:
    """Build chronological timeline distinguishing capture, user-reported, and server receipt times."""
    if not observations:
        return TemporalVerificationResult(
            timeline=[],
            is_stale=False,
            movement_detected=False,
            explanation="No observations available for temporal analysis.",
        )

    sorted_obs = sorted(observations, key=lambda o: o.created_at)
    timeline: list[dict] = []
    locations_seen: list[str] = []

    for obs in sorted_obs:
        loc_val = obs.normalized_attributes.get("location_marker")
        if loc_val:
            locations_seen.append(str(loc_val))
        img_times = [
            {
                "image_id": im.image_id,
                "captured_at": im.captured_at.isoformat() if im.captured_at else None,
                "user_reported_at": im.user_reported_at.isoformat() if im.user_reported_at else None,
                "server_received_at": im.server_received_at.isoformat(),
            }
            for im in obs.images
        ]
        timeline.append(
            {
                "observation_id": obs.observation_id,
                "created_at": obs.created_at.isoformat(),
                "location_marker": loc_val,
                "image_timestamps": img_times,
            }
        )

    latest = sorted_obs[-1].created_at
    latest_utc = latest if latest.tzinfo else latest.replace(tzinfo=UTC)
    is_stale = (datetime.now(UTC) - latest_utc) > timedelta(hours=stale_threshold_hours)
    movement_detected = len(dict.fromkeys(locations_seen)) > 1

    if movement_detected:
        explanation = f"Equipment relocation sequence observed across locations: {' -> '.join(dict.fromkeys(locations_seen))}."
    elif is_stale:
        explanation = f"Latest observation ({latest_utc.isoformat()}) exceeds {stale_threshold_hours}h freshness window."
    else:
        explanation = f"Timeline contains {len(sorted_obs)} observation(s); latest is within freshness window."

    return TemporalVerificationResult(
        timeline=timeline,
        is_stale=is_stale,
        movement_detected=movement_detected,
        explanation=explanation,
    )
