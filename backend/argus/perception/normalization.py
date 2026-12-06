"""Decimal-safe unit normalization and cautious identifier normalization."""

import re
from decimal import Decimal, InvalidOperation

# Maps unit string -> (physical_dimension, canonical_unit, factor_to_canonical)
_UNIT_TABLE: dict[str, tuple[str, str, Decimal]] = {
    # Voltage -> V
    "v": ("voltage", "V", Decimal("1")),
    "volt": ("voltage", "V", Decimal("1")),
    "volts": ("voltage", "V", Decimal("1")),
    "kv": ("voltage", "V", Decimal("1000")),
    # Current -> A
    "a": ("current", "A", Decimal("1")),
    "amp": ("current", "A", Decimal("1")),
    "amps": ("current", "A", Decimal("1")),
    "ma": ("current", "A", Decimal("0.001")),
    # Real Power -> kW
    "w": ("real_power", "kW", Decimal("0.001")),
    "kw": ("real_power", "kW", Decimal("1")),
    "mw": ("real_power", "kW", Decimal("1000")),
    # Apparent Power -> kVA (strictly distinct from real_power kW!)
    "va": ("apparent_power", "kVA", Decimal("0.001")),
    "kva": ("apparent_power", "kVA", Decimal("1")),
    "mva": ("apparent_power", "kVA", Decimal("1000")),
    # Mass -> kg
    "kg": ("mass", "kg", Decimal("1")),
    "t": ("mass", "kg", Decimal("1000")),
    "tonne": ("mass", "kg", Decimal("1000")),
    "tonnes": ("mass", "kg", Decimal("1000")),
    # Length -> mm
    "mm": ("length", "mm", Decimal("1")),
    "cm": ("length", "mm", Decimal("10")),
    "m": ("length", "mm", Decimal("1000")),
    # Cooling capacity -> kW_cooling (1 refrigeration ton = 3.51685 kW)
    "rt": ("cooling_capacity", "kW_cooling", Decimal("3.51685")),
    "ton_cooling": ("cooling_capacity", "kW_cooling", Decimal("3.51685")),
    "tons_cooling": ("cooling_capacity", "kW_cooling", Decimal("3.51685")),
    "kw_cooling": ("cooling_capacity", "kW_cooling", Decimal("1")),
}


class IncompatibleUnitError(ValueError):
    """Raised when attempting to convert between different physical dimensions."""


def normalize_quantity(
    value: float | int | str,
    unit: str | None,
) -> tuple[float | str, str | None, str | None]:
    """Normalize a numeric quantity to its canonical dimension unit using Decimal arithmetic.

    Returns (normalized_value, canonical_unit, physical_dimension).
    """
    if unit is None or not unit.strip():
        return (value if isinstance(value, (int, float)) else str(value), None, None)

    unit_key = unit.strip().lower()
    if unit_key not in _UNIT_TABLE:
        return (value if isinstance(value, (int, float)) else str(value), unit.strip(), None)

    dimension, canonical_unit, factor = _UNIT_TABLE[unit_key]
    try:
        dec_val = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        return (str(value), canonical_unit, dimension)

    normalized_dec = (dec_val * factor).normalize()
    return (float(normalized_dec), canonical_unit, dimension)


def convert_quantity(value: float | int | str, from_unit: str, to_unit: str) -> float:
    """Convert between two units of the exact same physical dimension."""
    fk = from_unit.strip().lower()
    tk = to_unit.strip().lower()
    if fk not in _UNIT_TABLE or tk not in _UNIT_TABLE:
        raise IncompatibleUnitError(f"Unsupported unit conversion: '{from_unit}' -> '{to_unit}'.")
    f_dim, _, f_factor = _UNIT_TABLE[fk]
    t_dim, _, t_factor = _UNIT_TABLE[tk]
    if f_dim != t_dim:
        raise IncompatibleUnitError(
            f"Cannot convert '{from_unit}' ({f_dim}) to '{to_unit}' ({t_dim})."
        )
    dec_val = Decimal(str(value))
    return float((dec_val * f_factor) / t_factor)


def normalize_identifier(raw: str | None) -> str | None:
    """Cautiously normalize identifier formatting (whitespace, uppercase, underscore->hyphen).

    Does NOT alter characters like O/0 or I/1 to avoid merging distinct IDs.
    """
    if raw is None:
        return None
    cleaned = re.sub(r"\s+", "", raw.strip()).upper().replace("_", "-")
    return cleaned or None
