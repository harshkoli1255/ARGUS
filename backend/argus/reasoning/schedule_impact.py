"""Schedule dependency and downstream exposure analysis using ConstructionEvidenceGraph."""

import networkx as nx

from argus.evidence.graph import ConstructionEvidenceGraph
from argus.reasoning.context_retrieval import FocusedAssetContext
from argus.schemas.inspection import ScheduleImpactResult


def analyze_schedule_impact(
    graph: ConstructionEvidenceGraph,
    ctx: FocusedAssetContext,
) -> ScheduleImpactResult:
    """Traverse recorded schedule DAG dependencies without inventing ungrounded delay durations."""
    if not ctx.schedule_activities:
        return ScheduleImpactResult(
            exact_delay_calculable=False,
            explanation="No schedule activities are linked to this asset in project records.",
        )

    associated = [a.activity_id for a in ctx.schedule_activities]
    directly_affected: set[str] = set()
    transitively_exposed: set[str] = set()
    completed: set[str] = set()
    unresolved_prereqs: set[str] = set()
    paths: list[list[str]] = []

    sched_dag = nx.DiGraph()
    for u, v, d in graph.graph.edges(data=True):
        if d.get("relation") == "DEPENDS_ON_ACTIVITY":
            sched_dag.add_edge(v, u)  # predecessor -> successor

    for act in ctx.schedule_activities:
        if act.status.upper() == "COMPLETED":
            completed.add(act.activity_id)
            continue

        # Check unresolved predecessors
        for pred_id in act.predecessor_ids:
            pred_node = graph.graph.nodes.get(pred_id, {})
            if str(pred_node.get("status", "")).upper() != "COMPLETED":
                unresolved_prereqs.add(pred_id)

        if act.activity_id in sched_dag:
            succs = list(sched_dag.successors(act.activity_id))
            directly_affected.update(succs)
            desc = nx.descendants(sched_dag, act.activity_id)
            transitively_exposed.update(desc - set(succs))
            for target in desc:
                for p in nx.all_simple_paths(sched_dag, act.activity_id, target):
                    paths.append(p)

    return ScheduleImpactResult(
        associated_activities=associated,
        directly_affected=sorted(directly_affected),
        transitively_exposed=sorted(transitively_exposed),
        completed_activities=sorted(completed),
        unresolved_prerequisites=sorted(unresolved_prereqs),
        dependency_paths=paths[:20],
        exact_delay_calculable=False,
        explanation=(
            f"Linked to {len(associated)} activity(ies); {len(directly_affected)} directly dependent "
            f"and {len(transitively_exposed)} transitively exposed. Exact critical-path delay "
            "cannot be calculated without activity calendars and resource-duration constraints."
        ),
    )
