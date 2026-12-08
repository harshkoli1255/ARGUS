import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Code2, Search } from "lucide-react";
import { argusApi } from "../api/client";
import { useArgus } from "../context/ArgusContext";
import { SelectField, StatusBadge, SurfaceCard } from "../components/ui/Primitives";
import { formatTimestamp } from "../utils/labels";

export function EquipmentInventoryPage() {
  const { context } = useArgus();
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("ALL");

  const assets = context?.assets ?? [];
  const categories = ["ALL", ...Array.from(new Set(assets.map((a) => a.category)))];

  const filtered = assets.filter((a) => {
    const matchesCat = category === "ALL" || a.category === category;
    if (!matchesCat) return false;
    if (!search.trim()) return true;
    const q = search.toLowerCase();
    return (
      a.tag_number.toLowerCase().includes(q) ||
      a.model_number.toLowerCase().includes(q) ||
      a.planned_location_id.toLowerCase().includes(q)
    );
  });

  return (
    <SurfaceCard
      title="Equipment Inventory"
      subtitle={`${filtered.length} of ${assets.length} asset(s) shown`}
      action={
        <div className="flex flex-wrap gap-2 text-xs">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[var(--argus-muted)]" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search tag, model, zone..."
              className="h-9 rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)] py-1.5 pl-9 pr-3 text-[var(--argus-text)] focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
            />
          </div>
          <SelectField
            aria-label="Filter Category"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
          >
            {categories.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </SelectField>
        </div>
      }
    >
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-[var(--argus-border)] text-[var(--argus-muted)]">
            <tr>
              <th className="py-3 pr-4 font-semibold">Tag</th>
              <th className="py-3 pr-4 font-semibold">Category</th>
              <th className="py-3 pr-4 font-semibold">Model</th>
              <th className="py-3 pr-4 font-semibold">Planned Zone</th>
              <th className="py-3 pr-4 font-semibold">Last Known</th>
              <th className="py-3 font-semibold">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--argus-border)]">
            {filtered.map((a) => (
              <tr key={a.asset_id} className="hover:bg-[var(--argus-subtle)]/60">
                <td className="py-3 pr-4 font-mono">
                  <Link
                    to={`/equipment/${a.asset_id}`}
                    className="font-semibold text-indigo-600 hover:underline dark:text-indigo-400"
                  >
                    {a.tag_number}
                  </Link>
                </td>
                <td className="py-3 pr-4 font-medium text-[var(--argus-text)]">{a.category}</td>
                <td className="py-3 pr-4 font-mono text-[var(--argus-muted)]">{a.model_number}</td>
                <td className="py-3 pr-4 font-mono text-[var(--argus-text)]">
                  {a.planned_location_id}
                </td>
                <td className="py-3 pr-4 font-mono text-[var(--argus-muted)]">
                  {a.last_known_location_id ?? "—"}
                </td>
                <td className="py-3">
                  <StatusBadge status={a.status} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </SurfaceCard>
  );
}

export function EquipmentDetailPage() {
  const { assetId } = useParams();
  const { context, selectedProjectId } = useArgus();
  const [history, setHistory] = useState<Awaited<
    ReturnType<typeof argusApi.getEquipmentHistory>
  > | null>(null);
  const [showRawTimeline, setShowRawTimeline] = useState(false);

  const asset = context?.assets.find(
    (a) => a.asset_id === assetId || a.tag_number === assetId,
  );

  useEffect(() => {
    if (!selectedProjectId || !assetId) return;
    void argusApi
      .getEquipmentHistory(selectedProjectId, assetId)
      .then(setHistory)
      .catch(() => setHistory(null));
  }, [assetId, selectedProjectId]);

  if (!asset) {
    return (
      <SurfaceCard title="Equipment Not Found">
        <p className="text-xs text-[var(--argus-muted)]">
          Asset <code>{assetId}</code> was not found in {selectedProjectId}.{" "}
          <Link to="/equipment" className="font-semibold text-indigo-600 underline dark:text-indigo-400">
            Back to inventory
          </Link>
        </p>
      </SurfaceCard>
    );
  }

  return (
    <div className="space-y-5">
      <Link
        to="/equipment"
        className="inline-flex items-center gap-1.5 text-xs font-semibold text-indigo-600 hover:underline dark:text-indigo-400"
      >
        <ArrowLeft className="h-3.5 w-3.5" />
        Back to Equipment Inventory
      </Link>

      <SurfaceCard
        title={`${asset.tag_number} — ${asset.name}`}
        subtitle={`${asset.category} · ${asset.manufacturer} · Model ${asset.model_number}`}
        action={<StatusBadge status={asset.status} />}
      >
        <div className="grid gap-3 text-xs sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/50 p-3.5">
            <div className="text-[var(--argus-muted)]">Serial Number</div>
            <div className="mt-1 font-mono font-medium text-[var(--argus-text)]">
              {asset.serial_number ?? "—"}
            </div>
          </div>
          <div className="rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/50 p-3.5">
            <div className="text-[var(--argus-muted)]">Planned Zone</div>
            <div className="mt-1 font-mono font-medium text-indigo-600 dark:text-indigo-400">
              {asset.planned_location_id}
            </div>
          </div>
          <div className="rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/50 p-3.5">
            <div className="text-[var(--argus-muted)]">Specification</div>
            <div className="mt-1 font-mono font-medium text-[var(--argus-text)]">
              {asset.spec_id}
            </div>
          </div>
          <div className="rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/50 p-3.5">
            <div className="text-[var(--argus-muted)]">PO Line</div>
            <div className="mt-1 font-mono font-medium text-[var(--argus-text)]">
              {asset.po_line_id}
            </div>
          </div>
        </div>
      </SurfaceCard>

      <SurfaceCard
        title="Contextual Lifecycle Timeline"
        subtitle={history?.note ?? "Historical observations and inspections"}
      >
        {!history ? (
          <p className="text-xs text-[var(--argus-muted)]">Loading lifecycle history...</p>
        ) : (
          <div className="space-y-3 text-xs">
            <div className="flex flex-wrap gap-4 text-[var(--argus-muted)]">
              <span>
                Last Observed:{" "}
                <strong className="font-mono text-[var(--argus-text)]">
                  {history.last_observed_at ? formatTimestamp(history.last_observed_at) : "Never"}
                </strong>
              </span>
              <span>
                Last Reported Zone:{" "}
                <strong className="font-mono text-indigo-600 dark:text-indigo-400">
                  {history.last_reported_location ?? "Unknown"}
                </strong>
              </span>
              <span>
                Movement Detected:{" "}
                <strong className="text-[var(--argus-text)]">
                  {String(history.movement_between_observations)}
                </strong>
              </span>
            </div>
            <div className="flex items-center justify-between pt-1">
              <div className="text-[11px] font-semibold text-[var(--argus-text)]">
                Inspection &amp; Observation Events ({history.inspection_timeline.length} inspections ·{" "}
                {history.observation_timeline.length} observations)
              </div>
              <button
                type="button"
                onClick={() => setShowRawTimeline((prev) => !prev)}
                className="argus-press inline-flex items-center gap-1 rounded-lg border border-[var(--argus-border)] bg-[var(--argus-surface)] px-2.5 py-1 text-[11px] font-medium text-[var(--argus-muted)] hover:text-[var(--argus-text)]"
              >
                <Code2 className="h-3 w-3" />
                {showRawTimeline ? "Hide Raw JSON" : "Raw JSON"}
              </button>
            </div>

            {showRawTimeline ? (
              <pre className="max-h-64 overflow-auto rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/60 p-3.5 font-mono text-[11px] text-[var(--argus-muted)]">
                {JSON.stringify(
                  {
                    observations: history.observation_timeline,
                    inspections: history.inspection_timeline,
                  },
                  null,
                  2,
                )}
              </pre>
            ) : (
              <div className="grid gap-3 md:grid-cols-2">
                <div className="space-y-2 rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/40 p-3.5">
                  <div className="font-semibold text-[var(--argus-text)]">
                    Observations ({history.observation_timeline.length})
                  </div>
                  {history.observation_timeline.length === 0 ? (
                    <p className="text-[var(--argus-muted)]">No observations recorded.</p>
                  ) : (
                    history.observation_timeline.map((item, idx) => {
                      const rec = item as Record<string, unknown>;
                      return (
                        <div
                          key={String(rec.observation_id ?? idx)}
                          className="rounded-lg border border-[var(--argus-border)] bg-[var(--argus-surface)] px-3 py-2"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-mono font-semibold text-indigo-600 dark:text-indigo-400">
                              {String(rec.observation_id ?? `OBS-${idx + 1}`)}
                            </span>
                            {rec.location_id ? (
                              <span className="font-mono text-[11px] text-[var(--argus-muted)]">
                                {String(rec.location_id)}
                              </span>
                            ) : null}
                          </div>
                          {rec.created_at ? (
                            <div className="mt-0.5 text-[11px] text-[var(--argus-muted)]">
                              {formatTimestamp(String(rec.created_at))}
                            </div>
                          ) : null}
                        </div>
                      );
                    })
                  )}
                </div>

                <div className="space-y-2 rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/40 p-3.5">
                  <div className="font-semibold text-[var(--argus-text)]">
                    Inspections ({history.inspection_timeline.length})
                  </div>
                  {history.inspection_timeline.length === 0 ? (
                    <p className="text-[var(--argus-muted)]">No inspections recorded.</p>
                  ) : (
                    history.inspection_timeline.map((item, idx) => {
                      const rec = item as Record<string, unknown>;
                      const inspId = String(rec.inspection_id ?? `INSP-${idx + 1}`);
                      return (
                        <Link
                          key={inspId}
                          to={`/investigations/${encodeURIComponent(inspId)}`}
                          className="block rounded-lg border border-[var(--argus-border)] bg-[var(--argus-surface)] px-3 py-2 hover:border-indigo-300"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-mono font-semibold text-indigo-600 dark:text-indigo-400">
                              {inspId}
                            </span>
                            {rec.status ? <StatusBadge status={String(rec.status)} /> : null}
                          </div>
                        </Link>
                      );
                    })
                  )}
                </div>
              </div>
            )}
          </div>
        )}
      </SurfaceCard>
    </div>
  );
}
