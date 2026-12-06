# Entity Resolution Engine (`backend/argus/reasoning/entity_resolution.py`)

## Candidate Scoring & Thresholds
- Exact `asset_tag` match: `+0.55` (fuzzy RapidFuzz `>= 85%`: `+0.25 * ratio`)
- Exact `serial_number` match: `+0.35`
- Exact `model_number` match: `+0.15`
- Category / manufacturer match: `+0.08` / `+0.05`
- **Circularity Prevention:** `planned_location_id` is NEVER used as identity evidence.
- **Conflict Gate:** If `asset_tag` matches Asset A and `serial_number` matches Asset B, returns `CONFLICTING_IDENTIFIERS` without selecting either.
- **Ambiguity Gate:** Top candidate margin `< 0.15` or score `< 0.50` returns `AMBIGUOUS_MATCH` (`matched_asset_id=None`).
