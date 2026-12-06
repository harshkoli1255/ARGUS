"""Deterministic specification verification engine with Decimal-safe unit normalization."""

from decimal import Decimal

from argus.perception.normalization import (
    IncompatibleUnitError,
    convert_quantity,
    normalize_identifier,
    normalize_quantity,
)
from argus.reasoning.context_retrieval import FocusedAssetContext
from argus.schemas.inspection import (
    AttributeEvidenceState,
    EvidenceReference,
    FusedAttribute,
    PerceptionResult,
    SpecCheckStatus,
    SpecVerificationCheck,
)

# Maps canonical spec keys -> (expected_unit, candidate_observed_keys)
_SPEC_KEY_MAP: dict[str, tuple[str | None, list[str]]] = {
    "voltage_v": ("V", ["voltage", "voltage_v"]),
    "current_rating_a": ("A", ["current_rating", "current_rating_a"]),
    "cooling_capacity_kw": ("kW_cooling", ["cooling_capacity", "cooling_capacity_kw", "power_rating"]),
    "power_rating_kva": ("kVA", ["power_rating", "power_rating_kva"]),
    "motor_power_kw": ("kW", ["power_rating", "motor_power_kw"]),
    "airflow_cfm": ("CFM", ["airflow_cfm", "airflow"]),
    "flow_rate_gpm": ("GPM", ["flow_rate_gpm", "flow_rate"]),
    "weight_kg": ("kg", ["weight", "weight_kg"]),
    "phase": (None, ["phase"]),
    "refrigerant": (None, ["refrigerant"]),
}


def _find_observed_attr(
    observations: list[PerceptionResult], candidate_names: list[str]
) -> tuple[FusedAttribute | None, EvidenceReference | None]:
    for obs in reversed(observations):
        for attr in obs.fused_attributes:
            if attr.name.lower() in candidate_names:
                ev = obs.evidence_references[0] if obs.evidence_references else None
                return attr, ev
    return None, None


def verify_specifications(
    ctx: FocusedAssetContext,
    observations: list[PerceptionResult],
    tolerances: dict[str, Decimal] | None = None,
) -> list[SpecVerificationCheck]:
    """Compare observed equipment attributes against approved specification & PO expectations."""
    if ctx.asset is None:
        return []

    checks: list[SpecVerificationCheck] = []
    asset = ctx.asset
    exp_ev = (
        EvidenceReference(
            source_id=ctx.evidence_entries[0].source_id,
            source_type="spec",
            document_name=ctx.evidence_entries[0].relative_path,
            record_identifier=asset.asset_id,
            excerpt=ctx.evidence_entries[0].excerpt,
            document_revision=ctx.evidence_entries[0].document_revision,
            provenance="evidence_registry",
            content_hash=ctx.evidence_entries[0].content_hash,
        )
        if ctx.evidence_entries
        else None
    )

    # 1. Model number & category checks
    for attr_name, expected_val in [("model_number", asset.model_number), ("category", asset.category)]:
        obs_attr, obs_ev = _find_observed_attr(observations, [attr_name])
        if obs_attr is None:
            checks.append(
                SpecVerificationCheck(
                    attribute=attr_name,
                    expected_value=expected_val,
                    status=SpecCheckStatus.MISSING_OBSERVATION,
                    expected_evidence=exp_ev,
                    explanation=f"'{attr_name}' was not observed in physical evidence.",
                )
            )
            continue
        if obs_attr.evidence_state == AttributeEvidenceState.CONFLICTING:
            checks.append(
                SpecVerificationCheck(
                    attribute=attr_name,
                    expected_value=expected_val,
                    observed_value=obs_attr.raw_value,
                    status=SpecCheckStatus.CONFLICTING_EVIDENCE,
                    expected_evidence=exp_ev,
                    observed_evidence=obs_ev,
                    explanation=f"Conflicting physical observations for '{attr_name}'.",
                )
            )
            continue

        obs_norm = normalize_identifier(str(obs_attr.normalized_value or obs_attr.raw_value))
        exp_norm = normalize_identifier(str(expected_val))
        matched = obs_norm == exp_norm
        checks.append(
            SpecVerificationCheck(
                attribute=attr_name,
                expected_value=expected_val,
                observed_value=obs_attr.raw_value,
                normalized_expected=exp_norm,
                normalized_observed=obs_norm,
                status=SpecCheckStatus.MATCH if matched else SpecCheckStatus.MISMATCH,
                expected_evidence=exp_ev,
                observed_evidence=obs_ev,
                explanation=(
                    f"Observed '{obs_attr.raw_value}' matches expected '{expected_val}'."
                    if matched
                    else f"Observed '{obs_attr.raw_value}' differs from expected '{expected_val}'."
                ),
            )
        )

    # 2. Technical specification attribute checks
    if ctx.specification is None:
        checks.append(
            SpecVerificationCheck(
                attribute="equipment_specification",
                expected_value=asset.spec_id,
                status=SpecCheckStatus.MISSING_REQUIREMENT,
                explanation=f"Specification '{asset.spec_id}' is missing from project records.",
            )
        )
        return checks

    doc_tolerances = tolerances or {}
    for spec_key, expected_val in ctx.specification.attributes.items():
        exp_unit, obs_keys = _SPEC_KEY_MAP.get(spec_key, (None, [spec_key]))
        obs_attr, obs_ev = _find_observed_attr(observations, obs_keys)
        if obs_attr is None:
            checks.append(
                SpecVerificationCheck(
                    attribute=spec_key,
                    expected_value=expected_val,
                    expected_unit=exp_unit,
                    status=SpecCheckStatus.MISSING_OBSERVATION,
                    expected_evidence=exp_ev,
                    explanation=f"Required spec '{spec_key}' not observed on site.",
                )
            )
            continue

        if isinstance(expected_val, (int, float)) and exp_unit is not None:
            try:
                obs_unit = obs_attr.unit or exp_unit
                if exp_unit == "kW_cooling" and obs_unit.lower() == "kw":
                    # Explicit cooling capacity context
                    obs_unit = "kW_cooling"
                converted_obs = convert_quantity(obs_attr.raw_value, obs_unit, exp_unit)
                tol = doc_tolerances.get(spec_key, Decimal("0"))
                diff = abs(Decimal(str(converted_obs)) - Decimal(str(expected_val)))
                matched = diff <= tol
                checks.append(
                    SpecVerificationCheck(
                        attribute=spec_key,
                        expected_value=expected_val,
                        observed_value=obs_attr.raw_value,
                        expected_unit=exp_unit,
                        observed_unit=obs_attr.unit,
                        normalized_expected=float(expected_val),
                        normalized_observed=converted_obs,
                        tolerance=str(tol) if tol > 0 else None,
                        status=SpecCheckStatus.MATCH if matched else SpecCheckStatus.MISMATCH,
                        expected_evidence=exp_ev,
                        observed_evidence=obs_ev,
                        explanation=(
                            f"Converted observed {obs_attr.raw_value} {obs_unit} -> {converted_obs} {exp_unit} "
                            f"{'matches' if matched else 'mismatches'} expected {expected_val} {exp_unit}."
                        ),
                    )
                )
            except (IncompatibleUnitError, ValueError) as exc:
                norm_obs, norm_u, _ = normalize_quantity(obs_attr.raw_value, obs_attr.unit)
                checks.append(
                    SpecVerificationCheck(
                        attribute=spec_key,
                        expected_value=expected_val,
                        observed_value=obs_attr.raw_value,
                        expected_unit=exp_unit,
                        observed_unit=norm_u or obs_attr.unit,
                        normalized_observed=norm_obs,
                        status=SpecCheckStatus.INCOMPARABLE,
                        expected_evidence=exp_ev,
                        observed_evidence=obs_ev,
                        explanation=f"Incompatible physical dimensions: {exc}",
                    )
                )
        else:
            matched = normalize_identifier(str(obs_attr.raw_value)) == normalize_identifier(str(expected_val))
            checks.append(
                SpecVerificationCheck(
                    attribute=spec_key,
                    expected_value=expected_val,
                    observed_value=obs_attr.raw_value,
                    status=SpecCheckStatus.MATCH if matched else SpecCheckStatus.MISMATCH,
                    expected_evidence=exp_ev,
                    observed_evidence=obs_ev,
                    explanation=f"Observed '{obs_attr.raw_value}' vs expected '{expected_val}'.",
                )
            )

    return checks
