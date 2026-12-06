# Schedule Impact Analysis (`backend/argus/reasoning/schedule_impact.py`)

- Traverses `DEPENDS_ON_ACTIVITY` edges in `ConstructionEvidenceGraph` (`networkx.DiGraph`).
- Separates `associated_activities`, `directly_affected`, `transitively_exposed`, `completed_activities`, `unresolved_prerequisites`, and `dependency_paths`.
- **Honest Abstention:** `exact_delay_calculable=False` whenever activity calendars, durations, and resource constraints are absent—never fabricates critical-path delay days or financial losses.
