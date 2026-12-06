"""Multi-stage deterministic + RapidFuzz entity resolution engine.

Never uses expected installation location as decisive identity evidence (prevents circular reasoning).
Never forces a match when identifiers conflict or candidates are ambiguous.
"""

from rapidfuzz import fuzz

from argus.perception.normalization import normalize_identifier
from argus.schemas.domain import EquipmentAsset, ProjectContextBundle
from argus.schemas.inspection import (
    EntityMatch,
    EntityMatchStatus,
    EntityResolutionResult,
    PerceptionResult,
)


def _extract_obs_value(observations: list[PerceptionResult], attr_name: str) -> list[tuple[str, str]]:
    """Return list of (normalized_value, source_method) across observations."""
    out: list[tuple[str, str]] = []
    for obs in observations:
        for attr in obs.fused_attributes:
            if attr.name == attr_name and attr.raw_value is not None:
                norm = normalize_identifier(str(attr.normalized_value or attr.raw_value))
                if norm:
                    out.append((norm, ",".join(attr.extraction_methods)))
    return out


def resolve_entity(
    bundle: ProjectContextBundle,
    observations: list[PerceptionResult],
    asset_tag_hint: str | None = None,
) -> EntityResolutionResult:
    """Resolve physical observations to candidate EquipmentAsset records."""
    # Check for unresolved identity conflicts already flagged in perception
    for obs in observations:
        for conf in obs.conflicts:
            if conf.attribute_name in ("asset_tag", "serial_number", "model_number"):
                return EntityResolutionResult(
                    status=EntityMatchStatus.CONFLICTING_IDENTIFIERS,
                    matched_asset_id=None,
                    candidates=[],
                    top_margin=0.0,
                    contradictory_evidence=[conf.summary],
                    explanation=(
                        f"Identity conflict in observation {obs.observation_id}: {conf.summary}. "
                        "Refusing to select an asset automatically."
                    ),
                )

    obs_tags = _extract_obs_value(observations, "asset_tag")
    if not obs_tags and asset_tag_hint:
        norm_hint = normalize_identifier(asset_tag_hint)
        if norm_hint:
            obs_tags = [(norm_hint, "user_hint")]

    obs_serials = _extract_obs_value(observations, "serial_number")
    obs_models = _extract_obs_value(observations, "model_number")
    obs_cats = _extract_obs_value(observations, "category")
    obs_mfrs = _extract_obs_value(observations, "manufacturer")

    # Detect cross-asset authoritative identifier conflict (e.g., tag -> Asset A, serial -> Asset B)
    tag_matched_ids = {
        a.asset_id
        for a in bundle.assets
        for t, _ in obs_tags
        if normalize_identifier(a.tag_number) == t
    }
    serial_matched_ids = {
        a.asset_id
        for a in bundle.assets
        for s, _ in obs_serials
        if a.serial_number and normalize_identifier(a.serial_number) == s
    }
    if tag_matched_ids and serial_matched_ids and tag_matched_ids.isdisjoint(serial_matched_ids):
        return EntityResolutionResult(
            status=EntityMatchStatus.CONFLICTING_IDENTIFIERS,
            matched_asset_id=None,
            candidates=[],
            top_margin=0.0,
            contradictory_evidence=[
                f"Tag matches {sorted(tag_matched_ids)} while serial matches {sorted(serial_matched_ids)}."
            ],
            explanation=(
                "Authoritative identifier conflict: observed asset tag and serial number "
                "belong to different project assets."
            ),
        )

    candidates: list[EntityMatch] = []
    for asset in bundle.assets:
        score = 0.0
        reasons: list[str] = []

        asset_tag_norm = normalize_identifier(asset.tag_number)
        asset_serial_norm = normalize_identifier(asset.serial_number)
        asset_model_norm = normalize_identifier(asset.model_number)

        for t, src in obs_tags:
            if t == asset_tag_norm:
                score += 0.55
                reasons.append(f"Exact asset_tag match ({src})")
            else:
                ratio = fuzz.ratio(t, asset_tag_norm or "") / 100.0
                if ratio >= 0.85:
                    score += 0.25 * ratio
                    reasons.append(f"Fuzzy tag similarity ({ratio:.2f})")

        for s, src in obs_serials:
            if asset_serial_norm and s == asset_serial_norm:
                score += 0.35
                reasons.append(f"Exact serial_number match ({src})")

        for m, src in obs_models:
            if asset_model_norm and m == asset_model_norm:
                score += 0.15
                reasons.append(f"Model match ({src})")

        for c, _ in obs_cats:
            if normalize_identifier(asset.category) == c:
                score += 0.08
                reasons.append("Category match")

        for mfr, _ in obs_mfrs:
            if normalize_identifier(asset.manufacturer) == mfr:
                score += 0.05
                reasons.append("Manufacturer match")

        if score > 0.15:
            candidates.append(
                EntityMatch(
                    asset_id=asset.asset_id,
                    tag_number=asset.tag_number,
                    match_score=round(min(1.0, score), 3),
                    match_reasons=reasons,
                    ambiguous=False,
                )
            )

    candidates.sort(key=lambda c: c.match_score, reverse=True)
    if not candidates:
        return EntityResolutionResult(
            status=EntityMatchStatus.NO_MATCH,
            matched_asset_id=None,
            candidates=[],
            top_margin=0.0,
            explanation="No project asset matched the observed identifiers or attributes.",
        )

    top = candidates[0]
    second_score = candidates[1].match_score if len(candidates) > 1 else 0.0
    margin = round(top.match_score - second_score, 3)

    # Conservative ambiguity & acceptance thresholds
    if len(candidates) > 1 and (margin < 0.15 or top.match_score < 0.50):
        for c in candidates:
            c.ambiguous = True
        return EntityResolutionResult(
            status=EntityMatchStatus.AMBIGUOUS_MATCH,
            matched_asset_id=None,
            candidates=candidates[:5],
            top_margin=margin,
            explanation=(
                f"Top candidate '{top.tag_number}' (score={top.match_score}) lacks sufficient "
                f"margin ({margin}) over '{candidates[1].tag_number}'."
            ),
        )

    if top.match_score >= 0.85 or (top.match_score >= 0.55 and margin >= 0.25 and any("Exact" in r for r in top.match_reasons)):
        status = EntityMatchStatus.EXACT_MATCH if top.match_score >= 0.85 else EntityMatchStatus.STRONG_MATCH
        return EntityResolutionResult(
            status=status,
            matched_asset_id=top.asset_id,
            candidates=candidates[:5],
            top_margin=margin,
            supporting_evidence=top.match_reasons,
            explanation=f"Resolved to {top.tag_number} ({status.value}, heuristic_score={top.match_score}).",
        )

    return EntityResolutionResult(
        status=EntityMatchStatus.AMBIGUOUS_MATCH,
        matched_asset_id=None,
        candidates=candidates[:5],
        top_margin=margin,
        explanation=(
            f"Candidate '{top.tag_number}' (heuristic_score={top.match_score}) is below "
            "conservative acceptance threshold."
        ),
    )


def get_asset_by_id(bundle: ProjectContextBundle, asset_id: str | None) -> EquipmentAsset | None:
    """Safely look up an EquipmentAsset by asset_id."""
    if not asset_id:
        return None
    return next((a for a in bundle.assets if a.asset_id == asset_id), None)
