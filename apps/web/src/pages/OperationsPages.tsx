import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import {
  AlertCircle,
  AlertTriangle,
  ArrowLeft,
  CalendarClock,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  ChevronUp,
  Clock,
  ExternalLink,
  History,
  Inbox,
  Search,
  ShieldAlert,
  Wrench,
} from "lucide-react";
import { argusApi } from "../api/client";
import { useArgus } from "../context/ArgusContext";
import {
  EmptyState,
  NonClearanceBanner,
  SelectField,
  StatusBadge,
  SurfaceCard,
} from "../components/ui/Primitives";
import { formatTimestamp, humanizeFindingTitle, humanizeStatus } from "../utils/labels";
import type { EvidenceReference } from "../types/argus";

interface FindingOccurrence {
  inspection_id: string;
  result_version: number;
  updated_at?: string;
}

interface GroupedFinding {
  groupKey: string;
  finding_id: string;
  title: string;
  severity: string;
  category: string;
  summary: string;
  observed_value: unknown;
  expected_value: unknown;
  recommended_action: string;
  asset_tag: string;
  evidence_refs: EvidenceReference[];
  schedule_impact?: {
    directly_affected: string[];
    transitively_exposed: string[];
  } | null;
  latestInspectionId: string;
  latestVersion: number;
  latestTimestamp?: string;
  occurrences: FindingOccurrence[];
}

function FindingGlyph({ severity }: { severity: string }) {
  const s = severity.toUpperCase();
  if (s === "CRITICAL") {
    return <AlertCircle className="h-4 w-4 shrink-0 text-rose-600 dark:text-rose-400" />;
  }
  if (s === "WARNING") {
    return <AlertTriangle className="h-4 w-4 shrink-0 text-amber-600 dark:text-amber-400" />;
  }
  return <Clock className="h-4 w-4 shrink-0 text-slate-500 dark:text-slate-400" />;
}

export function ResolutionCenterPage() {
  const { inspections, agentRuns } = useArgus();
  const [severityFilter, setSeverityFilter] = useState("ALL");
  const [search, setSearch] = useState("");
  const [selectedKey, setSelectedKey] = useState<string>("");
  const [mobileDetailOpen, setMobileDetailOpen] = useState(false);
  const [showAuditHistory, setShowAuditHistory] = useState(false);
  const [showPlan, setShowPlan] = useState(false);

  const groupedFindings = useMemo(() => {
    const runTimeByInsp = new Map(
      agentRuns.filter((r) => r.inspection_id).map((r) => [r.inspection_id!, r.updated_at]),
    );
    const groupedMap = new Map<string, GroupedFinding>();
    for (const insp of inspections) {
      const tag = insp.matched_asset?.tag_number ?? "Unresolved";
      const ts = runTimeByInsp.get(insp.inspection_id);
      for (const f of insp.findings) {
        const groupKey = `${f.finding_id}::${tag}::${f.summary}`;
        const occ: FindingOccurrence = {
          inspection_id: insp.inspection_id,
          result_version: insp.result_version,
          updated_at: ts,
        };
        const existing = groupedMap.get(groupKey);
        if (!existing) {
          groupedMap.set(groupKey, {
            groupKey,
            finding_id: f.finding_id,
            title: humanizeFindingTitle(f.finding_id, f.summary),
            severity: f.severity,
            category: f.category,
            summary: f.summary,
            observed_value: f.observed_value,
            expected_value: f.expected_value,
            recommended_action: f.recommended_action,
            asset_tag: tag,
            evidence_refs: f.evidence_refs ?? [],
            schedule_impact: insp.schedule_impact,
            latestInspectionId: insp.inspection_id,
            latestVersion: insp.result_version,
            latestTimestamp: ts,
            occurrences: [occ],
          });
        } else {
          existing.occurrences.push(occ);
        }
      }
    }
    return Array.from(groupedMap.values());
  }, [inspections, agentRuns]);

  const filtered = useMemo(
    () =>
      groupedFindings.filter((f) => {
        if (severityFilter !== "ALL" && f.severity.toUpperCase() !== severityFilter) return false;
        if (!search.trim()) return true;
        const q = search.toLowerCase();
        return (
          f.title.toLowerCase().includes(q) ||
          f.summary.toLowerCase().includes(q) ||
          f.asset_tag.toLowerCase().includes(q) ||
          f.finding_id.toLowerCase().includes(q)
        );
      }),
    [groupedFindings, severityFilter, search],
  );

  const selectedFinding =
    filtered.find((f) => f.groupKey === selectedKey) ?? filtered[0] ?? null;

  const criticalCount = groupedFindings.filter((f) => f.severity.toUpperCase() === "CRITICAL").length;
  const warningCount = groupedFindings.filter((f) => f.severity.toUpperCase() === "WARNING").length;

  const seenActions = new Set<string>();
  const latestActions = agentRuns
    .flatMap((r) => r.recommended_actions)
    .filter((act) => {
      const key = `${act.priority}:${act.suggested_role}:${act.description}`;
      if (seenActions.has(key)) return false;
      seenActions.add(key);
      return true;
    });

  return (
    <div className="space-y-4">
      {/* Compact Header & Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="font-display text-lg font-bold text-[var(--argus-text)]">
            Findings
          </h2>
          <p className="text-xs text-[var(--argus-muted)]">
            {groupedFindings.length} unique issue(s) across {inspections.length} inspection(s) ·{" "}
            {criticalCount} critical · {warningCount} warning
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[var(--argus-muted)]" />
            <input
              type="text"
              aria-label="Search findings"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filter issues, tags..."
              className="h-9 w-48 rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)] pl-9 pr-3 text-xs text-[var(--argus-text)] focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 sm:w-56"
            />
          </div>
          <SelectField
            aria-label="Filter Severity"
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
          >
            <option value="ALL">All Severities</option>
            <option value="CRITICAL">Critical</option>
            <option value="WARNING">Warning</option>
            <option value="INFO">Info</option>
          </SelectField>
        </div>
      </div>

      {filtered.length === 0 ? (
        <EmptyState
          title="No findings match current filter"
          description="Confirmed discrepancies from ARGUS investigations appear here with schedule exposure and evidence citations."
        />
      ) : (
        <div className="overflow-hidden rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)]">
          <div className="grid lg:grid-cols-12">
            {/* Left: Compact Issue List */}
            <div
              className={`divide-y divide-[var(--argus-border)] border-b border-[var(--argus-border)] lg:col-span-5 lg:border-b-0 lg:border-r ${mobileDetailOpen ? "hidden lg:block" : "block"
                }`}
            >
              {filtered.map((f) => {
                const active = selectedFinding?.groupKey === f.groupKey;
                return (
                  <button
                    key={f.groupKey}
                    type="button"
                    onClick={() => {
                      setSelectedKey(f.groupKey);
                      setShowAuditHistory(false);
                      setMobileDetailOpen(true);
                    }}
                    className={`flex w-full items-start justify-between gap-3 px-4 py-3 text-left transition duration-150 ${active
                      ? "bg-indigo-50/70 dark:bg-indigo-500/10"
                      : "hover:bg-[var(--argus-subtle)]/70"
                      }`}
                  >
                    <div className="flex min-w-0 items-start gap-2.5">
                      <div className="mt-0.5">
                        <FindingGlyph severity={f.severity} />
                      </div>
                      <div className="min-w-0">
                        <div className="truncate text-sm font-medium text-[var(--argus-text)]">
                          {f.title}
                        </div>
                        <div className="mt-0.5 flex flex-wrap items-center gap-x-2 gap-y-0.5 text-xs text-[var(--argus-muted)]">
                          <span className="font-mono text-[11px]">{f.asset_tag}</span>
                          {f.occurrences.length > 1 ? (
                            <span>· {f.occurrences.length} inspections</span>
                          ) : null}
                          {f.latestTimestamp ? (
                            <span>· {formatTimestamp(f.latestTimestamp)}</span>
                          ) : null}
                        </div>
                      </div>
                    </div>
                    <div className="flex shrink-0 items-center gap-2">
                      <StatusBadge status={f.severity} />
                      <ChevronRight className="h-4 w-4 text-[var(--argus-muted)] lg:hidden" />
                    </div>
                  </button>
                );
              })}
            </div>

            {/* Right: Selected Issue Detail Panel */}
            <div
              className={`p-5 lg:col-span-7 ${mobileDetailOpen ? "block" : "hidden lg:block"
                }`}
            >
              {selectedFinding ? (
                <AnimatePresence mode="wait">
                  <motion.div
                    key={selectedFinding.groupKey}
                    initial={{ opacity: 0, y: 4 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0 }}
                    transition={{ duration: 0.14, ease: [0.23, 1, 0.32, 1] }}
                    className="space-y-5 text-xs"
                  >
                    <button
                      type="button"
                      onClick={() => setMobileDetailOpen(false)}
                      className="inline-flex items-center gap-1.5 text-xs font-semibold text-indigo-600 lg:hidden dark:text-indigo-400"
                    >
                      <ArrowLeft className="h-3.5 w-3.5" />
                      Back to issues
                    </button>

                    <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[var(--argus-border)] pb-4">
                      <div className="space-y-1">
                        <div className="flex items-center gap-2">
                          <FindingGlyph severity={selectedFinding.severity} />
                          <h3 className="font-display text-base font-bold text-[var(--argus-text)]">
                            {selectedFinding.title}
                          </h3>
                        </div>
                        <div className="flex flex-wrap items-center gap-2 text-[11px] text-[var(--argus-muted)]">
                          <span className="font-mono">{selectedFinding.finding_id}</span>
                          <span>·</span>
                          <span>Equipment: <strong className="font-mono text-[var(--argus-text)]">{selectedFinding.asset_tag}</strong></span>
                          <span>·</span>
                          <Link
                            to={`/investigations/${encodeURIComponent(selectedFinding.latestInspectionId)}`}
                            className="inline-flex items-center gap-1 font-mono text-indigo-600 hover:underline dark:text-indigo-400"
                          >
                            {selectedFinding.latestInspectionId} (v{selectedFinding.latestVersion})
                            <ExternalLink className="h-3 w-3" />
                          </Link>
                        </div>
                      </div>
                      <StatusBadge status={selectedFinding.severity} />
                    </div>

                    <div className="space-y-1.5">
                      <div className="text-[11px] font-semibold uppercase tracking-wide text-[var(--argus-muted)]">
                        Explanation
                      </div>
                      <p className="text-sm leading-relaxed text-[var(--argus-text)]">
                        {selectedFinding.summary}
                      </p>
                    </div>

                    {(selectedFinding.observed_value != null ||
                      selectedFinding.expected_value != null) && (
                        <div className="grid gap-3 border-y border-[var(--argus-border)] py-3 sm:grid-cols-2">
                          <div>
                            <div className="text-[11px] font-medium text-[var(--argus-muted)]">
                              Observed on Site
                            </div>
                            <div className="mt-0.5 font-mono text-xs font-medium text-[var(--argus-text)]">
                              {String(selectedFinding.observed_value ?? "—")}
                            </div>
                          </div>
                          <div>
                            <div className="text-[11px] font-medium text-[var(--argus-muted)]">
                              Expected in Records
                            </div>
                            <div className="mt-0.5 font-mono text-xs font-medium text-[var(--argus-text)]">
                              {String(selectedFinding.expected_value ?? "—")}
                            </div>
                          </div>
                        </div>
                      )}

                    <div className="space-y-1.5">
                      <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide text-[var(--argus-muted)]">
                        <Wrench className="h-3.5 w-3.5" />
                        Recommended Advisory Action
                      </div>
                      <p className="text-xs leading-relaxed text-[var(--argus-text)]">
                        {selectedFinding.recommended_action}
                      </p>
                    </div>

                    {selectedFinding.schedule_impact &&
                      selectedFinding.schedule_impact.directly_affected.length > 0 ? (
                      <div className="rounded-lg border border-amber-200/80 bg-amber-50/70 p-3 dark:border-amber-500/30 dark:bg-amber-950/20">
                        <div className="flex items-center gap-1.5 font-semibold text-amber-900 dark:text-amber-300">
                          <CalendarClock className="h-3.5 w-3.5" />
                          Potential Schedule Dependency Exposure
                        </div>
                        <p className="mt-1 font-mono text-[11px] text-[var(--argus-text)]">
                          Direct: {selectedFinding.schedule_impact.directly_affected.join(", ")}
                          {selectedFinding.schedule_impact.transitively_exposed.length > 0
                            ? ` · Transitive: ${selectedFinding.schedule_impact.transitively_exposed.join(", ")}`
                            : ""}
                        </p>
                        <p className="mt-1 text-[11px] text-[var(--argus-muted)]">
                          Dependency exposure only — exact critical-path delay is not calculated
                          without activity calendars and durations.
                        </p>
                      </div>
                    ) : null}

                    {selectedFinding.evidence_refs.length > 0 ? (
                      <div className="space-y-1.5">
                        <div className="text-[11px] font-semibold uppercase tracking-wide text-[var(--argus-muted)]">
                          Supporting Evidence
                        </div>
                        <div className="flex flex-wrap gap-1.5">
                          {selectedFinding.evidence_refs.map((ref) => (
                            <span
                              key={ref.source_id}
                              className="rounded-md border border-[var(--argus-border)] bg-[var(--argus-subtle)] px-2 py-0.5 font-mono text-[11px] text-[var(--argus-text)]"
                            >
                              {ref.source_id}
                            </span>
                          ))}
                        </div>
                      </div>
                    ) : null}

                    {selectedFinding.occurrences.length > 1 ? (
                      <div className="border-t border-[var(--argus-border)] pt-3">
                        <button
                          type="button"
                          onClick={() => setShowAuditHistory((v) => !v)}
                          className="inline-flex items-center gap-1.5 text-xs font-medium text-indigo-600 hover:underline dark:text-indigo-400"
                        >
                          <History className="h-3.5 w-3.5" />
                          Audit History ({selectedFinding.occurrences.length} inspections)
                          {showAuditHistory ? (
                            <ChevronUp className="h-3.5 w-3.5" />
                          ) : (
                            <ChevronDown className="h-3.5 w-3.5" />
                          )}
                        </button>
                        {showAuditHistory ? (
                          <ul className="mt-2 space-y-1 pl-1 font-mono text-[11px] text-[var(--argus-muted)]">
                            {selectedFinding.occurrences.map((occ) => (
                              <li key={`${occ.inspection_id}-v${occ.result_version}`}>
                                <Link
                                  to={`/investigations/${encodeURIComponent(occ.inspection_id)}`}
                                  className="text-indigo-600 hover:underline dark:text-indigo-400"
                                >
                                  {occ.inspection_id}
                                </Link>{" "}
                                · v{occ.result_version} · {formatTimestamp(occ.updated_at)}
                              </li>
                            ))}
                          </ul>
                        ) : null}
                      </div>
                    ) : null}
                  </motion.div>
                </AnimatePresence>
              ) : null}
            </div>
          </div>
        </div>
      )}

      {latestActions.length > 0 ? (
        <div className="rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)]">
          <button
            type="button"
            onClick={() => setShowPlan((v) => !v)}
            className="flex w-full items-center justify-between px-4 py-3 text-left text-xs font-semibold text-[var(--argus-text)] hover:bg-[var(--argus-subtle)]/50"
          >
            <span>Ordered Advisory Plan ({latestActions.length} action(s) — human approval required)</span>
            {showPlan ? (
              <ChevronUp className="h-4 w-4 text-[var(--argus-muted)]" />
            ) : (
              <ChevronDown className="h-4 w-4 text-[var(--argus-muted)]" />
            )}
          </button>
          {showPlan ? (
            <div className="divide-y divide-[var(--argus-border)] border-t border-[var(--argus-border)] text-xs">
              {latestActions.slice(0, 10).map((act, i) => (
                <div key={`${act.action_id}-${i}`} className="px-4 py-2.5">
                  <span className="font-mono font-semibold text-indigo-600 dark:text-indigo-400">
                    P{act.priority} [{act.suggested_role}]
                  </span>{" "}
                  <span className="text-[var(--argus-text)]">{act.description}</span>
                </div>
              ))}
            </div>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}

export function ReviewQueuePage() {
  const { reviewQueue, inspections, selectedProjectId, refreshProjectData } = useArgus();
  const [statusFilter, setStatusFilter] = useState<string>("ALL");
  const [selectedReviewId, setSelectedReviewId] = useState<string>("");
  const [mobileDetailOpen, setMobileDetailOpen] = useState(false);
  const [reasonById, setReasonById] = useState<Record<string, string>>({});
  const [err, setErr] = useState<string | null>(null);

  const availableStatuses = useMemo(
    () => Array.from(new Set(reviewQueue.map((r) => r.status.toUpperCase()))),
    [reviewQueue],
  );

  const filteredQueue = useMemo(
    () =>
      reviewQueue.filter(
        (item) => statusFilter === "ALL" || item.status.toUpperCase() === statusFilter,
      ),
    [reviewQueue, statusFilter],
  );

  const selectedItem =
    filteredQueue.find((r) => r.review_id === selectedReviewId) ?? filteredQueue[0] ?? null;
  const linkedInspection = selectedItem
    ? inspections.find((i) => i.inspection_id === selectedItem.inspection_id) ?? null
    : null;
  const pendingCount = reviewQueue.filter(
    (r) => r.status === "OPEN" || r.status === "ACKNOWLEDGED",
  ).length;

  const handleAction = async (reviewId: string, status: string) => {
    setErr(null);
    const reason = reasonById[reviewId]?.trim() ?? "";
    try {
      await argusApi.updateReviewStatus(selectedProjectId, reviewId, status, reason);
      await refreshProjectData();
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Failed to update review item");
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="font-display text-lg font-bold text-[var(--argus-text)]">
            Review Queue
          </h2>
          <p className="text-xs text-[var(--argus-muted)]">
            {pendingCount} pending escalation(s) · {reviewQueue.length} total item(s)
          </p>
        </div>

        {availableStatuses.length > 0 ? (
          <div className="flex flex-wrap items-center gap-1 rounded-lg border border-[var(--argus-border)] bg-[var(--argus-surface)] p-0.5 text-xs">
            <button
              type="button"
              onClick={() => setStatusFilter("ALL")}
              className={`rounded-md px-2.5 py-1 font-medium transition ${statusFilter === "ALL"
                ? "bg-indigo-600 text-white"
                : "text-[var(--argus-muted)] hover:text-[var(--argus-text)]"
                }`}
            >
              All ({reviewQueue.length})
            </button>
            {availableStatuses.map((st) => (
              <button
                key={st}
                type="button"
                onClick={() => setStatusFilter(st)}
                className={`rounded-md px-2.5 py-1 font-medium transition ${statusFilter === st
                  ? "bg-indigo-600 text-white"
                  : "text-[var(--argus-muted)] hover:text-[var(--argus-text)]"
                  }`}
              >
                {humanizeStatus(st)}
              </button>
            ))}
          </div>
        ) : null}
      </div>

      <NonClearanceBanner />

      {filteredQueue.length === 0 ? (
        <EmptyState
          title="Review queue is empty"
          description="Consequential or conflicting inspections appear here for documented human acknowledgement."
        />
      ) : (
        <div className="overflow-hidden rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)]">
          <div className="grid lg:grid-cols-12">
            {/* Left Panel: Compact Inbox List */}
            <div
              className={`divide-y divide-[var(--argus-border)] border-b border-[var(--argus-border)] lg:col-span-5 lg:max-h-[640px] lg:overflow-y-auto lg:border-b-0 lg:border-r ${mobileDetailOpen ? "hidden lg:block" : "block"
                }`}
            >
              {filteredQueue.map((item) => {
                const active = selectedItem?.review_id === item.review_id;
                const rowInsp = inspections.find((i) => i.inspection_id === item.inspection_id);
                const rowTitle = rowInsp?.findings[0]
                  ? humanizeFindingTitle(rowInsp.findings[0].finding_id, rowInsp.findings[0].summary)
                  : rowInsp?.status === "VERIFIED_AGAINST_RECORDS"
                    ? "Record verification review"
                    : "Inspection requires human review";
                const rowTag = rowInsp?.matched_asset?.tag_number;
                return (
                  <button
                    key={item.review_id}
                    type="button"
                    onClick={() => {
                      setSelectedReviewId(item.review_id);
                      setErr(null);
                      setMobileDetailOpen(true);
                    }}
                    className={`flex w-full items-start justify-between gap-3 px-4 py-3 text-left transition duration-150 ${active
                      ? "bg-indigo-50/70 dark:bg-indigo-500/10"
                      : "hover:bg-[var(--argus-subtle)]/70"
                      }`}
                  >
                    <div className="flex min-w-0 items-start gap-2.5">
                      <Inbox className="mt-0.5 h-4 w-4 shrink-0 text-[var(--argus-muted)]" />
                      <div className="min-w-0">
                        <div className="line-clamp-2 text-sm font-medium text-[var(--argus-text)]">
                          {rowTitle}
                        </div>
                        <div className="mt-0.5 flex flex-wrap items-center gap-1.5 text-[11px] text-[var(--argus-muted)]">
                          {rowTag ? <span className="font-mono text-[var(--argus-text)]">{rowTag}</span> : null}
                          {rowTag ? <span>·</span> : null}
                          <span className="font-mono">{item.inspection_id}</span>
                          <span>·</span>
                          <span>{formatTimestamp(item.updated_at)}</span>
                        </div>
                      </div>
                    </div>
                    <div className="flex shrink-0 items-center gap-2">
                      <StatusBadge status={item.status} />
                      <ChevronRight className="h-4 w-4 text-[var(--argus-muted)] lg:hidden" />
                    </div>
                  </button>
                );
              })}
            </div>

            {/* Right Panel: Selected Review Details & Single Form */}
            <div
              className={`p-5 lg:col-span-7 ${mobileDetailOpen ? "block" : "hidden lg:block"
                }`}
            >
              {selectedItem ? (
                <div className="space-y-4 text-xs">
                  <button
                    type="button"
                    onClick={() => setMobileDetailOpen(false)}
                    className="inline-flex items-center gap-1.5 text-xs font-semibold text-indigo-600 lg:hidden dark:text-indigo-400"
                  >
                    <ArrowLeft className="h-3.5 w-3.5" />
                    Back to inbox
                  </button>

                  <div className="flex flex-wrap items-start justify-between gap-2 border-b border-[var(--argus-border)] pb-3.5">
                    <div>
                      <h3 className="font-display text-base font-bold text-[var(--argus-text)]">
                        {selectedItem.reason_needed}
                      </h3>
                      <div className="mt-1 flex flex-wrap items-center gap-2 font-mono text-[11px] text-[var(--argus-muted)]">
                        <span>{selectedItem.review_id}</span>
                        <span>·</span>
                        <Link
                          to={`/investigations/${encodeURIComponent(selectedItem.inspection_id)}`}
                          className="inline-flex items-center gap-1 text-indigo-600 hover:underline dark:text-indigo-400"
                        >
                          {selectedItem.inspection_id}
                          <ExternalLink className="h-3 w-3" />
                        </Link>
                        <span>·</span>
                        <span>
                          clearance_granted={String(selectedItem.engineering_clearance_granted)}
                        </span>
                      </div>
                    </div>
                    <StatusBadge status={selectedItem.status} />
                  </div>

                  {linkedInspection ? (
                    <div className="space-y-2 rounded-lg border border-[var(--argus-border)] bg-[var(--argus-subtle)]/50 p-3.5">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-[var(--argus-text)]">
                          Associated Inspection Verdict
                        </span>
                        <StatusBadge status={linkedInspection.status} />
                      </div>
                      {linkedInspection.findings.length > 0 ? (
                        <ul className="space-y-1 text-[var(--argus-muted)]">
                          {linkedInspection.findings.map((f) => (
                            <li key={f.finding_id}>
                              • <strong className="text-[var(--argus-text)]">{humanizeFindingTitle(f.finding_id)}</strong>: {f.summary}
                            </li>
                          ))}
                        </ul>
                      ) : null}
                    </div>
                  ) : null}

                  {selectedItem.evidence_references.length > 0 ? (
                    <div className="space-y-1.5">
                      <div className="text-[11px] font-semibold uppercase tracking-wide text-[var(--argus-muted)]">
                        Supporting Evidence
                      </div>
                      <div className="flex flex-wrap gap-1.5">
                        {selectedItem.evidence_references.map((ref) => (
                          <span
                            key={ref.source_id}
                            className="rounded-md border border-[var(--argus-border)] bg-[var(--argus-subtle)] px-2 py-0.5 font-mono text-[11px] text-[var(--argus-text)]"
                          >
                            {ref.source_id}
                          </span>
                        ))}
                      </div>
                    </div>
                  ) : null}

                  {selectedItem.resolution_notes ? (
                    <div className="flex items-start gap-2 rounded-lg border border-emerald-200 bg-emerald-50/70 p-3 text-emerald-900 dark:border-emerald-500/30 dark:bg-emerald-950/20 dark:text-emerald-200">
                      <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
                      <div>
                        <span className="font-semibold">Documented Note:</span>{" "}
                        {selectedItem.resolution_notes}
                      </div>
                    </div>
                  ) : null}

                  {err ? (
                    <div className="flex items-center gap-2 rounded-lg border border-rose-200 bg-rose-50 p-3 text-rose-800 dark:border-rose-500/40 dark:bg-rose-950/30 dark:text-rose-200">
                      <ShieldAlert className="h-4 w-4 shrink-0" />
                      <span>{err}</span>
                    </div>
                  ) : null}

                  {selectedItem.status === "OPEN" || selectedItem.status === "ACKNOWLEDGED" ? (
                    <div className="space-y-3 border-t border-[var(--argus-border)] pt-4">
                      <label
                        htmlFor="review-reason-input"
                        className="block font-semibold text-[var(--argus-text)]"
                      >
                        Documented Review Reason (required to mark reviewed)
                      </label>
                      <textarea
                        id="review-reason-input"
                        rows={2}
                        value={reasonById[selectedItem.review_id] ?? ""}
                        onChange={(e) =>
                          setReasonById((prev) => ({
                            ...prev,
                            [selectedItem.review_id]: e.target.value,
                          }))
                        }
                        placeholder="Record verification findings, field supervisor sign-off, or escalation decision..."
                        className="w-full rounded-lg border border-[var(--argus-border)] bg-[var(--argus-surface)] p-2.5 text-xs text-[var(--argus-text)] focus:border-indigo-500 focus:outline-none"
                      />
                      <div className="flex flex-wrap gap-2">
                        <button
                          type="button"
                          onClick={() => void handleAction(selectedItem.review_id, "ACKNOWLEDGED")}
                          className="argus-press h-9 rounded-lg border border-[var(--argus-border)] bg-[var(--argus-subtle)] px-3.5 font-semibold text-[var(--argus-text)] hover:bg-[var(--argus-border)]/50"
                        >
                          Acknowledge
                        </button>
                        <button
                          type="button"
                          onClick={() => void handleAction(selectedItem.review_id, "REVIEWED")}
                          className="argus-press h-9 rounded-lg bg-indigo-600 px-3.5 font-semibold text-white hover:bg-indigo-700"
                        >
                          Mark Reviewed
                        </button>
                      </div>
                      <p className="text-[11px] text-[var(--argus-muted)]">
                        Reviewing acknowledges the escalation in workflow logs; it does not resolve
                        physical site discrepancies or grant installation clearance.
                      </p>
                    </div>
                  ) : null}
                </div>
              ) : null}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export function AgentConsolePage() {
  const { agentRuns } = useArgus();
  const [selectedRunId, setSelectedRunId] = useState<string>("");

  const activeRun =
    agentRuns.find((r) => r.run_id === selectedRunId) ?? agentRuns[0] ?? null;

  return (
    <SurfaceCard
      title="Agent Activity & Execution Traces"
      subtitle="Real tool execution history, decision-policy reasons, and budget consumption"
    >
      {agentRuns.length === 0 || !activeRun ? (
        <EmptyState
          title="No agent runs recorded"
          description="Start an investigation in Investigate to inspect step-by-step tool execution traces."
        />
      ) : (
        <div className="space-y-4 text-xs">
          <div className="flex flex-wrap gap-2">
            {agentRuns.map((r) => (
              <button
                key={r.run_id}
                type="button"
                onClick={() => setSelectedRunId(r.run_id)}
                className={`rounded-xl border px-3 py-1.5 font-mono transition ${activeRun.run_id === r.run_id
                  ? "border-indigo-500 bg-indigo-50 text-indigo-700 dark:border-indigo-400 dark:bg-indigo-950/50 dark:text-indigo-200"
                  : "border-[var(--argus-border)] bg-[var(--argus-surface)] text-[var(--argus-muted)]"
                  }`}
              >
                {r.run_id} · {humanizeStatus(r.state)}
              </button>
            ))}
          </div>

          <div className="grid gap-3 sm:grid-cols-4">
            <div className="rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/50 p-3">
              <div className="text-[var(--argus-muted)]">State</div>
              <div className="mt-1">
                <StatusBadge status={activeRun.state} />
              </div>
            </div>
            <div className="rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/50 p-3">
              <div className="text-[var(--argus-muted)]">Tool Calls / Cycles</div>
              <div className="mt-1 font-mono font-medium text-[var(--argus-text)]">
                {activeRun.budget_used.tool_calls} calls · {activeRun.budget_used.evidence_cycles}{" "}
                cycle(s)
              </div>
            </div>
            <div className="rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/50 p-3">
              <div className="text-[var(--argus-muted)]">Elapsed Time</div>
              <div className="mt-1 font-mono font-medium text-[var(--argus-text)]">
                {activeRun.budget_used.elapsed_ms} ms
              </div>
            </div>
            <div className="rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/50 p-3">
              <div className="text-[var(--argus-muted)]">Tokens / Est. Cost</div>
              <div className="mt-1 font-mono font-medium text-[var(--argus-text)]">
                {activeRun.budget_used.total_tokens} tok · ${activeRun.budget_used.estimated_cost_usd}
              </div>
            </div>
          </div>

          <div className="space-y-2">
            <h3 className="text-sm font-semibold text-[var(--argus-text)]">
              Executed Tool Timeline ({activeRun.tool_history.length} steps)
            </h3>
            {activeRun.tool_history.map((step) => (
              <div
                key={step.step_id}
                className="rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)] p-3.5"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono font-semibold text-indigo-600 dark:text-indigo-400">
                    {step.step_id} · {step.tool_name}
                  </span>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-[11px] text-[var(--argus-muted)]">
                      {step.from_state} → {step.to_state}
                    </span>
                    <span className="font-mono text-[11px] text-[var(--argus-muted)]">
                      {step.duration_ms} ms
                    </span>
                    <StatusBadge status={step.status} />
                  </div>
                </div>
                <p className="mt-1.5 text-[var(--argus-muted)]">
                  <strong className="text-[var(--argus-text)]">Policy:</strong> {step.policy_reason}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}
    </SurfaceCard>
  );
}
