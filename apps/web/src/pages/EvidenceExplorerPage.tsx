import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertCircle,
  ChevronDown,
  ChevronUp,
  ExternalLink,
  FileCheck2,
  RotateCcw,
  Search,
  ZoomIn,
  ZoomOut,
} from "lucide-react";
import { argusApi } from "../api/client";
import { useArgus } from "../context/ArgusContext";
import { EmptyState, SelectField, StatusBadge } from "../components/ui/Primitives";
import { humanizeFindingTitle, humanizeStatus } from "../utils/labels";

export function EvidenceExplorerPage() {
  const { observations, inspections, context, selectedProjectId } = useArgus();
  const [selectedObsId, setSelectedObsId] = useState<string>("");
  const [selectedImgIdx, setSelectedImgIdx] = useState<number>(0);
  const [obsQuery, setObsQuery] = useState<string>("");
  const [zoom, setZoom] = useState<number>(1);
  const [resolvedRecord, setResolvedRecord] = useState<Record<string, unknown> | null>(null);
  const [resolveErr, setResolveErr] = useState<string | null>(null);
  const [showTechDetails, setShowTechDetails] = useState<boolean>(false);
  const [showAllRegistry, setShowAllRegistry] = useState<boolean>(false);
  const [showRawResolved, setShowRawResolved] = useState<boolean>(false);

  const filteredObs = useMemo(() => {
    if (!obsQuery.trim()) return observations;
    const q = obsQuery.toLowerCase();
    return observations.filter(
      (o) =>
        o.observation_id.toLowerCase().includes(q) ||
        o.fused_attributes.some((a) =>
          String(a.normalized_value ?? a.raw_value).toLowerCase().includes(q),
        ),
    );
  }, [observations, obsQuery]);

  const activeObs =
    filteredObs.find((o) => o.observation_id === selectedObsId) ?? filteredObs[0] ?? null;

  // Strictly associate only an inspection whose observation_ids include activeObs.observation_id.
  // Never guess or fall back to an unrelated inspection.
  const activeInsp = useMemo(
    () =>
      activeObs
        ? inspections.find((i) => i.observation_ids.includes(activeObs.observation_id)) ?? null
        : null,
    [activeObs, inspections],
  );

  const activeImages = activeObs?.images ?? [];
  const activeImage = activeImages[selectedImgIdx] ?? activeImages[0] ?? null;

  const handleResolveSource = async (sourceId: string) => {
    if (!selectedProjectId) return;
    setResolveErr(null);
    try {
      const data = await argusApi.resolveEvidence(selectedProjectId, sourceId);
      setResolvedRecord(data);
    } catch (e) {
      setResolveErr(e instanceof Error ? e.message : "Failed to resolve source document");
    }
  };

  const referencedIds = useMemo(() => {
    const ids = new Set<string>();
    if (activeInsp) {
      for (const r of activeInsp.evidence_references) ids.add(r.source_id);
      for (const f of activeInsp.findings) {
        for (const r of f.evidence_refs) ids.add(r.source_id);
      }
    }
    return ids;
  }, [activeInsp]);

  const registryEntries = context?.evidence_registry ?? [];
  const linkedRegistry = registryEntries.filter((e) => referencedIds.has(e.source_id));

  return (
    <div className="space-y-4">
      {/* Compact Header & Observation Selector */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="font-display text-lg font-bold text-[var(--argus-text)]">
            Evidence Explorer
          </h2>
          <p className="text-xs text-[var(--argus-muted)]">
            {observations.length} sanitized observation(s) · {registryEntries.length} registry links
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[var(--argus-muted)]" />
            <input
              type="text"
              aria-label="Search observations"
              value={obsQuery}
              onChange={(e) => {
                setObsQuery(e.target.value);
                setSelectedImgIdx(0);
                setZoom(1);
              }}
              placeholder="Search tag or ID..."
              className="h-9 w-44 rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)] pl-9 pr-3 text-xs text-[var(--argus-text)] focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
            />
          </div>
          {filteredObs.length > 0 ? (
            <SelectField
              aria-label="Select Observation"
              value={activeObs?.observation_id ?? ""}
              onChange={(e) => {
                setSelectedObsId(e.target.value);
                setSelectedImgIdx(0);
                setZoom(1);
                setResolvedRecord(null);
              }}
              className="font-mono"
            >
              {filteredObs.map((o) => (
                <option key={o.observation_id} value={o.observation_id}>
                  {o.observation_id} ({o.images.length} img)
                </option>
              ))}
            </SelectField>
          ) : null}
        </div>
      </div>

      {!activeObs ? (
        <EmptyState
          title="No matching observations"
          description="Run an inspection in Investigate to capture sanitized image evidence, or clear your search filter."
        />
      ) : (
        <div className="grid gap-5 lg:grid-cols-12">
          {/* Left Column: Main Evidence Gallery & Extracted Attributes */}
          <div className="space-y-4 lg:col-span-7">
            <div className="overflow-hidden rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)]">
              <div className="flex items-center justify-between border-b border-[var(--argus-border)] px-4 py-2.5 text-xs">
                <span className="font-medium text-[var(--argus-text)]">
                  Sanitized Physical Evidence
                  {activeImages.length > 1
                    ? ` (${selectedImgIdx + 1} of ${activeImages.length})`
                    : ""}
                </span>
                <div className="flex items-center gap-1">
                  <button
                    type="button"
                    aria-label="Zoom out"
                    onClick={() => setZoom((z) => Math.max(0.5, z - 0.25))}
                    className="flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--argus-border)] text-[var(--argus-muted)] hover:text-[var(--argus-text)]"
                  >
                    <ZoomOut className="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    aria-label="Zoom in"
                    onClick={() => setZoom((z) => Math.min(2.5, z + 0.25))}
                    className="flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--argus-border)] text-[var(--argus-muted)] hover:text-[var(--argus-text)]"
                  >
                    <ZoomIn className="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    aria-label="Reset zoom"
                    onClick={() => setZoom(1)}
                    className="flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--argus-border)] text-[var(--argus-muted)] hover:text-[var(--argus-text)]"
                  >
                    <RotateCcw className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>

              {activeImage ? (
                <div className="overflow-auto bg-[var(--argus-subtle)]/40 p-4">
                  <img
                    src={argusApi.sanitizedImageUrl(
                      selectedProjectId,
                      activeObs.observation_id,
                      activeImage.image_id,
                    )}
                    alt={`Sanitized evidence ${activeImage.image_id}`}
                    style={{ transform: `scale(${zoom})`, transformOrigin: "top left" }}
                    className="mx-auto max-h-72 w-auto rounded-lg object-contain transition-transform duration-150"
                  />
                </div>
              ) : null}

              {/* Thumbnails if multiple images */}
              {activeImages.length > 1 ? (
                <div className="flex gap-2 border-t border-[var(--argus-border)] px-4 py-2.5">
                  {activeImages.map((im, idx) => (
                    <button
                      key={im.image_id}
                      type="button"
                      onClick={() => {
                        setSelectedImgIdx(idx);
                        setZoom(1);
                      }}
                      className={`overflow-hidden rounded-lg border p-0.5 ${
                        idx === selectedImgIdx
                          ? "border-indigo-500 ring-2 ring-indigo-500/20"
                          : "border-[var(--argus-border)]"
                      }`}
                    >
                      <img
                        src={argusApi.sanitizedImageUrl(
                          selectedProjectId,
                          activeObs.observation_id,
                          im.image_id,
                        )}
                        alt={`Thumbnail ${idx + 1}`}
                        className="h-12 w-16 rounded object-cover"
                      />
                    </button>
                  ))}
                </div>
              ) : null}

              {/* Extracted Attributes */}
              {activeObs.fused_attributes.length > 0 ? (
                <div className="border-t border-[var(--argus-border)] p-4">
                  <div className="mb-2 text-xs font-semibold text-[var(--argus-text)]">
                    Extracted Attributes
                  </div>
                  <div className="divide-y divide-[var(--argus-border)] rounded-lg border border-[var(--argus-border)] text-xs">
                    {activeObs.fused_attributes.map((a) => (
                      <div
                        key={`${a.name}-${a.evidence_state}`}
                        className="flex items-center justify-between gap-3 px-3 py-2"
                      >
                        <span className="text-[var(--argus-muted)]">{a.name}</span>
                        <span className="text-right font-medium text-[var(--argus-text)]">
                          {String(a.normalized_value ?? a.raw_value)} {a.unit ?? ""}{" "}
                          <span className="ml-1 text-[11px] font-normal text-[var(--argus-muted)]">
                            · {humanizeStatus(a.evidence_state)}
                          </span>
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              ) : null}

              {/* Expandable Technical Details */}
              <div className="border-t border-[var(--argus-border)]">
                <button
                  type="button"
                  onClick={() => setShowTechDetails((v) => !v)}
                  className="flex w-full items-center justify-between px-4 py-2.5 text-left text-xs font-medium text-[var(--argus-muted)] hover:text-[var(--argus-text)]"
                >
                  <span>Technical Image Metadata</span>
                  {showTechDetails ? (
                    <ChevronUp className="h-3.5 w-3.5" />
                  ) : (
                    <ChevronDown className="h-3.5 w-3.5" />
                  )}
                </button>
                {showTechDetails && activeImage ? (
                  <div className="border-t border-[var(--argus-border)] bg-[var(--argus-subtle)]/40 px-4 py-3 font-mono text-[11px] text-[var(--argus-muted)]">
                    <div>observation_id: {activeObs.observation_id}</div>
                    <div>image_id: {activeImage.image_id}</div>
                    <div>
                      dimensions: {activeImage.width}×{activeImage.height} · metadata_stripped:{" "}
                      {String(activeImage.metadata_stripped)}
                    </div>
                  </div>
                ) : null}
              </div>
            </div>
          </div>

          {/* Right Column: Linked Inspection & Supporting Digital Records */}
          <div className="space-y-4 lg:col-span-5">
            {/* Linked Verification Verdict */}
            <div className="rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)] p-4 text-xs">
              <div className="flex items-center justify-between gap-2 border-b border-[var(--argus-border)] pb-3">
                <div>
                  <div className="text-sm font-semibold text-[var(--argus-text)]">
                    Verification Status
                  </div>
                  {activeInsp ? (
                    <Link
                      to={`/investigations/${encodeURIComponent(activeInsp.inspection_id)}`}
                      className="inline-flex items-center gap-1 font-mono text-[11px] text-indigo-600 hover:underline dark:text-indigo-400"
                    >
                      {activeInsp.inspection_id} (v{activeInsp.result_version})
                      <ExternalLink className="h-3 w-3" />
                    </Link>
                  ) : (
                    <span className="text-[11px] text-[var(--argus-muted)]">
                      No linked inspection
                    </span>
                  )}
                </div>
                {activeInsp ? <StatusBadge status={activeInsp.status} /> : null}
              </div>

              <div className="mt-3">
                {!activeInsp ? (
                  <p className="text-[var(--argus-muted)]">
                    No inspection is linked to <span className="font-mono">{activeObs.observation_id}</span>.
                    Run verification in Investigate to link findings and citations.
                  </p>
                ) : activeInsp.findings.length === 0 ? (
                  activeInsp.status === "VERIFIED_AGAINST_RECORDS" ? (
                    <p className="rounded-lg border border-emerald-200 bg-emerald-50/70 p-3 text-emerald-900 dark:border-emerald-500/30 dark:bg-emerald-950/25 dark:text-emerald-200">
                      No discrepancies found against checked project records.
                    </p>
                  ) : (
                    <div className="flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50/80 p-3 text-amber-950 dark:border-amber-500/35 dark:bg-amber-950/25 dark:text-amber-200">
                      <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600 dark:text-amber-400" />
                      <p className="leading-relaxed">
                        No discrepancies have been established yet. Additional evidence is required
                        before verification can be completed.
                      </p>
                    </div>
                  )
                ) : (
                  <div className="divide-y divide-[var(--argus-border)]">
                    {activeInsp.findings.map((f) => (
                      <div key={f.finding_id} className="py-2.5 first:pt-0 last:pb-0">
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-medium text-[var(--argus-text)]">
                            {humanizeFindingTitle(f.finding_id, f.summary)}
                          </span>
                          <StatusBadge status={f.severity} />
                        </div>
                        <p className="mt-1 text-[var(--argus-muted)]">{f.summary}</p>
                        {f.evidence_refs.length > 0 ? (
                          <div className="mt-2 flex flex-wrap gap-1.5">
                            {f.evidence_refs.map((ref) => (
                              <button
                                key={ref.source_id}
                                type="button"
                                onClick={() => void handleResolveSource(ref.source_id)}
                                className="rounded-md border border-[var(--argus-border)] bg-[var(--argus-subtle)] px-2 py-0.5 font-mono text-[11px] text-indigo-600 hover:border-indigo-400 dark:text-indigo-400"
                              >
                                {ref.source_id}
                              </button>
                            ))}
                          </div>
                        ) : null}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            {/* Supporting Digital Project Records */}
            <div className="rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)] p-4 text-xs">
              <div className="flex items-center justify-between gap-2 border-b border-[var(--argus-border)] pb-3">
                <div className="text-sm font-semibold text-[var(--argus-text)]">
                  Supporting Project Records
                </div>
                <button
                  type="button"
                  onClick={() => setShowAllRegistry((v) => !v)}
                  className="text-[11px] font-medium text-indigo-600 hover:underline dark:text-indigo-400"
                >
                  {showAllRegistry
                    ? "Show linked only"
                    : `Browse all (${registryEntries.length})`}
                </button>
              </div>

              <div className="mt-3 space-y-2">
                {(showAllRegistry ? registryEntries.slice(0, 20) : linkedRegistry).length === 0 ? (
                  <p className="text-[var(--argus-muted)]">
                    No direct document citations on this observation. Click{" "}
                    <strong>Browse all</strong> to inspect project registry entries.
                  </p>
                ) : (
                  <div className="max-h-48 divide-y divide-[var(--argus-border)] overflow-y-auto rounded-lg border border-[var(--argus-border)]">
                    {(showAllRegistry ? registryEntries.slice(0, 20) : linkedRegistry).map(
                      (entry) => (
                        <button
                          key={entry.source_id}
                          type="button"
                          onClick={() => void handleResolveSource(entry.source_id)}
                          className="flex w-full items-center justify-between px-3 py-2 text-left hover:bg-[var(--argus-subtle)]/60"
                        >
                          <span className="truncate font-mono text-[11px] text-indigo-600 dark:text-indigo-400">
                            {entry.source_id}
                          </span>
                          <span className="ml-2 shrink-0 text-[11px] text-[var(--argus-muted)]">
                            {entry.document_type}
                          </span>
                        </button>
                      ),
                    )}
                  </div>
                )}

                {resolveErr ? (
                  <p className="text-rose-600 dark:text-rose-400">{resolveErr}</p>
                ) : null}

                {resolvedRecord ? (
                  <div className="rounded-lg border border-[var(--argus-border)] bg-[var(--argus-subtle)]/50 p-3">
                    <div className="mb-2 flex items-center justify-between gap-2">
                      <div className="flex items-center gap-1.5 font-semibold text-[var(--argus-text)]">
                        <FileCheck2 className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
                        Resolved Source Record
                      </div>
                      <button
                        type="button"
                        onClick={() => setShowRawResolved((prev) => !prev)}
                        className="rounded border border-[var(--argus-border)] bg-[var(--argus-surface)] px-2 py-0.5 text-[11px] font-medium text-[var(--argus-muted)] hover:text-[var(--argus-text)]"
                      >
                        {showRawResolved ? "Formatted" : "Raw JSON"}
                      </button>
                    </div>
                    {showRawResolved ? (
                      <pre className="max-h-52 overflow-auto font-mono text-[11px] text-[var(--argus-muted)]">
                        {JSON.stringify(resolvedRecord, null, 2)}
                      </pre>
                    ) : (
                      <dl className="grid gap-2 sm:grid-cols-2">
                        {Object.entries(resolvedRecord).map(([k, v]) => (
                          <div
                            key={k}
                            className="rounded-md border border-[var(--argus-border)] bg-[var(--argus-surface)] px-2.5 py-1.5"
                          >
                            <dt className="text-[10px] font-medium text-[var(--argus-muted)]">
                              {humanizeStatus(k)}
                            </dt>
                            <dd className="mt-0.5 break-all font-mono text-[11px] text-[var(--argus-text)]">
                              {typeof v === "object" && v !== null ? JSON.stringify(v) : String(v ?? "—")}
                            </dd>
                          </div>
                        ))}
                      </dl>
                    )}
                  </div>
                ) : null}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
