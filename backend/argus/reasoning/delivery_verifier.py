"""Purchase order and delivery receipt quantity reconciliation."""

from argus.reasoning.context_retrieval import FocusedAssetContext
from argus.schemas.inspection import DeliveryReconciliationResult, PerceptionResult


def reconcile_delivery(
    ctx: FocusedAssetContext,
    observations: list[PerceptionResult],
) -> DeliveryReconciliationResult:
    """Reconcile ordered quantity, recorded deliveries, and physically observed packaging quantity."""
    if ctx.po_line is None:
        return DeliveryReconciliationResult(
            status="ABSTAINED",
            explanation="No purchase order line associated; quantity reconciliation abstained.",
        )

    ordered = ctx.po_line.ordered_quantity
    seen_delivery_ids: set[str] = set()
    dup_ids: list[str] = []
    prev_received = 0
    for d in ctx.deliveries:
        if d.delivery_id in seen_delivery_ids:
            dup_ids.append(d.delivery_id)
            continue
        seen_delivery_ids.add(d.delivery_id)
        prev_received += d.received_quantity

    obs_qty: int | None = None
    for obs in reversed(observations):
        raw_q = obs.normalized_attributes.get("quantity")
        if raw_q is not None:
            try:
                obs_qty = int(float(str(raw_q)))
                break
            except ValueError:
                pass

    outstanding = max(0, ordered - prev_received)
    limitations = [
        "Packaging label quantity is not conclusive proof of internal crate contents without physical count."
    ]

    if dup_ids:
        return DeliveryReconciliationResult(
            ordered_quantity=ordered,
            previously_received_quantity=prev_received,
            observed_quantity=obs_qty,
            outstanding_quantity=outstanding,
            status="CONFLICT",
            explanation=f"Duplicate delivery references detected: {dup_ids}.",
            limitations=limitations,
        )

    if obs_qty is not None and obs_qty > ordered:
        return DeliveryReconciliationResult(
            ordered_quantity=ordered,
            previously_received_quantity=prev_received,
            observed_quantity=obs_qty,
            outstanding_quantity=outstanding,
            status="MISMATCH",
            explanation=f"Observed quantity ({obs_qty}) exceeds PO ordered quantity ({ordered}).",
            limitations=limitations,
        )

    if not ctx.deliveries:
        return DeliveryReconciliationResult(
            ordered_quantity=ordered,
            previously_received_quantity=0,
            observed_quantity=obs_qty,
            outstanding_quantity=ordered,
            status="PARTIAL_DELIVERY",
            explanation=f"No delivery receipt recorded yet for PO ordered quantity ({ordered}).",
            limitations=limitations,
        )

    if prev_received < ordered and (obs_qty is None or prev_received + obs_qty < ordered):
        return DeliveryReconciliationResult(
            ordered_quantity=ordered,
            previously_received_quantity=prev_received,
            observed_quantity=obs_qty,
            outstanding_quantity=outstanding,
            status="PARTIAL_DELIVERY",
            explanation=(
                f"Partial delivery: recorded={prev_received}, observed={obs_qty}, ordered={ordered} ({outstanding} outstanding)."
            ),
            limitations=limitations,
        )

    return DeliveryReconciliationResult(
        ordered_quantity=ordered,
        previously_received_quantity=prev_received,
        observed_quantity=obs_qty,
        outstanding_quantity=0,
        status="MATCH",
        explanation=f"Recorded deliveries ({prev_received}) match PO ordered quantity ({ordered}).",
        limitations=limitations,
    )
