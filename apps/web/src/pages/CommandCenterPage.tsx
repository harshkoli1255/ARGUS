import { useState } from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import {
  AlertTriangle,
  ArrowRight,
  Camera,
  CheckCircle2,
  ClipboardList,
  Layers,
  MapPin,
  ShieldAlert,
} from "lucide-react";
import { useArgus } from "../context/ArgusContext";
import {
  EmptyState,
  MetricTile,
  NonClearanceBanner,
  StatusBadge,
  SurfaceCard,
} from "../components/ui/Primitives";
import { formatTimestamp, humanizeStatus } from "../utils/labels";
import type { InspectionResult } from "../types/argus";

const CHART_COLORS = [
  "#4F46E5", // Indigo
  "#10B981", // Emerald
  "#0EA5E9", // Sky
  "#F59E0B", // Amber
  "#8B5CF6", // Violet
  "#EC4899", // Pink
  "#14B8A6", // Teal
  "#64748B", // Slate
];

function ConstructionIllustration() {
  return (
    <svg
      width="88"
      height="72"
      viewBox="0 0 88 72"
      fill="none"
      aria-hidden="true"
      className="hidden shrink-0 sm:block"
    >
      <rect x="6" y="10" width="54" height="52" rx="10" fill="#EEF2FF" className="dark:fill-indigo-950/60" />
      <path d="M18 24H48M18 34H42M18 44H34" stroke="#6366F1" strokeWidth="2.5" strokeLinecap="round" />
      <circle cx="64" cy="46" r="18" fill="#ECFDF5" stroke="#10B981" strokeWidth="2.5" className="dark:fill-emerald-950/70" />
      <path d="M56.5 46L61.5 51L71.5 41" stroke="#059669" strokeWidth="2.8" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function EquipmentDonutChart({
  categories,
  total,
}: {
  categories: [string, number][];
  total: number;
}) {
  const [hoveredCat, setHoveredCat] = useState<string | null>(null);

  if (categories.length === 0 || total === 0) {
    return <p className="text-xs text-[var(--argus-muted)]">No equipment records loaded.</p>;
  }

  const size = 148;
  const strokeWidth = 22;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  let cumulative = 0;

  const activeEntry = hoveredCat
    ? categories.find(([cat]) => cat === hoveredCat) ?? null
    : null;

  return (
    <div className="flex flex-col items-center gap-5 sm:flex-row sm:items-center">
      <div className="relative shrink-0">
        <svg
          width={size}
          height={size}
          viewBox={`0 0 ${size} ${size}`}
          role="img"
          aria-label={`Equipment breakdown across ${categories.length} categories totaling ${total} assets`}
        >
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke="var(--argus-subtle)"
            strokeWidth={strokeWidth}
          />
          {categories.map(([cat, count], idx) => {
            const fraction = count / total;
            const dash = fraction * circumference;
            const offset = -cumulative * circumference;
            cumulative += fraction;
            const isDimmed = hoveredCat !== null && hoveredCat !== cat;
            return (
              <circle
                key={cat}
                cx={size / 2}
                cy={size / 2}
                r={radius}
                fill="none"
                stroke={CHART_COLORS[idx % CHART_COLORS.length]}
                strokeWidth={hoveredCat === cat ? strokeWidth + 3 : strokeWidth}
                strokeDasharray={`${Math.max(dash - 1.5, 0)} ${circumference}`}
                strokeDashoffset={offset}
                transform={`rotate(-90 ${size / 2} ${size / 2})`}
                onMouseEnter={() => setHoveredCat(cat)}
                onMouseLeave={() => setHoveredCat(null)}
                style={{
                  opacity: isDimmed ? 0.35 : 1,
                  transition: "opacity 160ms ease, stroke-width 160ms ease",
                  cursor: "pointer",
                }}
              />
            );
          })}
        </svg>
        <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center px-4 text-center">
          <span className="font-display text-2xl font-bold text-[var(--argus-text)]">
            {activeEntry ? activeEntry[1] : total}
          </span>
          <span className="max-w-[76px] truncate text-[11px] text-[var(--argus-muted)]">
            {activeEntry ? activeEntry[0] : "Assets"}
          </span>
        </div>
      </div>

      <div className="grid w-full grid-cols-1 gap-1 text-xs">
        {categories.map(([cat, count], idx) => {
          const isActive = hoveredCat === cat;
          return (
            <div
              key={cat}
              onMouseEnter={() => setHoveredCat(cat)}
              onMouseLeave={() => setHoveredCat(null)}
              className={`flex cursor-pointer items-center justify-between gap-2 rounded-lg px-2 py-1 transition-colors ${
                isActive ? "bg-[var(--argus-subtle)]" : ""
              }`}
            >
              <span className="flex min-w-0 items-center gap-2">
                <span
                  className="h-2.5 w-2.5 shrink-0 rounded-full"
                  style={{ backgroundColor: CHART_COLORS[idx % CHART_COLORS.length] }}
                />
                <span className="truncate text-[var(--argus-text)]">{cat}</span>
              </span>
              <span className="shrink-0 font-semibold text-[var(--argus-muted)]">{count}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function summarizeInspectionHuman(insp: InspectionResult): string {
  if (insp.findings.length > 0) {
    const ids = insp.findings.map((f) => f.finding_id.toUpperCase());
    if (ids.some((id) => id.includes("LOCATION_MISMATCH"))) {
      return "Equipment staged or installed in an unexpected zone.";
    }
    if (ids.some((id) => id.includes("SPECIFICATION_MISMATCH"))) {
      return "Observed equipment specification differs from approved records.";
    }
    if (ids.some((id) => id.includes("PREREQUISITE"))) {
      return "Prerequisite schedule activities are incomplete.";
    }
    return insp.findings[0].summary;
  }
  if (insp.status === "VERIFIED_AGAINST_RECORDS") {
    return "Equipment and location verified against checked project records.";
  }
  if (insp.status === "NEEDS_MORE_EVIDENCE") {
    return insp.matched_asset
      ? "Equipment identified. Additional photo or location marker needed."
      : "Additional site evidence needed to identify equipment and zone.";
  }
  return "Inspection recorded for human review.";
}

export function CommandCenterPage() {
  const { context, inspections, agentRuns, reviewQueue, readiness, selectedProjectId } = useArgus();
  const [showGuide, setShowGuide] = useState<boolean>(() => {
    try {
      return window.localStorage.getItem("argus-hide-quickstart") !== "true";
    } catch {
      return true;
    }
  });
  const dismissGuide = () => {
    setShowGuide(false);
    try {
      window.localStorage.setItem("argus-hide-quickstart", "true");
    } catch {
      // ignore storage errors
    }
  };
  const runTimeByInsp = new Map(
    agentRuns.filter((r) => r.inspection_id).map((r) => [r.inspection_id!, r.updated_at]),
  );

  const sortedInspections = [...inspections].sort((a, b) => {
    const ta = runTimeByInsp.get(a.inspection_id) ?? "";
    const tb = runTimeByInsp.get(b.inspection_id) ?? "";
    return tb.localeCompare(ta);
  });

  const totalAssets = context?.assets.length ?? 0;
  const verifiedCount = inspections.filter(
    (i) => i.status === "VERIFIED_AGAINST_RECORDS",
  ).length;
  const openReviewCount = reviewQueue.filter(
    (r) => r.status === "OPEN" || r.status === "ACKNOWLEDGED",
  ).length;
  const totalFindings = inspections.reduce((sum, i) => sum + i.findings.length, 0);

  const categories = Object.entries(
    (context?.assets ?? []).reduce<Record<string, number>>((acc, a) => {
      acc[a.category] = (acc[a.category] ?? 0) + 1;
      return acc;
    }, {}),
  ).sort((a, b) => b[1] - a[1]);

  return (
    <div className="space-y-6">
      {/* Compact Hero / Project Welcome Banner */}
      <section className="argus-card rounded-2xl p-5 sm:p-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div className="flex items-center gap-4">
            <ConstructionIllustration />
            <div className="space-y-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded-md border border-indigo-200/80 bg-indigo-50 px-2 py-0.5 font-mono text-[11px] font-semibold text-indigo-700 dark:border-indigo-500/30 dark:bg-indigo-500/15 dark:text-indigo-300">
                  {selectedProjectId || "No Project"}
                </span>
                <span className="text-xs text-[var(--argus-muted)]">
                  {readiness?.model_provider?.configured
                    ? `AI Reasoning (${readiness.model_provider.model_name})`
                    : "Local OCR & QR Verification"}
                </span>
              </div>
              <h2 className="font-display text-xl font-bold tracking-tight sm:text-2xl">
                {context?.project.name ?? "From site evidence to project impact."}
              </h2>
              <p className="max-w-xl text-sm text-[var(--argus-muted)]">
                From site evidence to project impact — verify equipment against approved submittals,
                logical zones, and schedule dependencies.
              </p>
            </div>
          </div>

          <div className="flex flex-wrap gap-2.5">
            <Link
              to="/investigate"
              className="argus-press inline-flex min-h-[42px] items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 text-sm font-semibold text-white shadow-xs hover:bg-indigo-700"
            >
              <Camera className="h-4 w-4" />
              Start Investigation
            </Link>
            <Link
              to="/site-intelligence"
              className="argus-press inline-flex min-h-[42px] items-center gap-2 rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)] px-4 py-2 text-sm font-medium text-[var(--argus-text)] hover:bg-[var(--argus-subtle)]"
            >
              <MapPin className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
              View Site Map
            </Link>
          </div>
        </div>
      </section>

      {/* 3-Step Quick Guide for First-Time Users & Judges */}
      {showGuide ? (
        <section className="argus-card rounded-2xl p-4 sm:p-5">
          <div className="mb-3 flex items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-semibold text-[var(--argus-text)]">
                How ARGUS Works in 3 Steps
              </h3>
              <p className="text-xs text-[var(--argus-muted)]">
                Verify physical site equipment against digital project records in seconds
              </p>
            </div>
            <button
              type="button"
              onClick={dismissGuide}
              className="rounded-lg px-2.5 py-1 text-xs font-medium text-[var(--argus-muted)] hover:bg-[var(--argus-subtle)] hover:text-[var(--argus-text)]"
            >
              Hide guide
            </button>
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            <Link
              to="/investigate"
              className="argus-card-hover flex items-start gap-3 rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/50 p-3.5"
            >
              <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-indigo-600 text-xs font-bold text-white">
                1
              </span>
              <div>
                <div className="text-xs font-semibold text-[var(--argus-text)]">
                  Upload Photo or Sample
                </div>
                <p className="mt-0.5 text-[11px] leading-relaxed text-[var(--argus-muted)]">
                  Drop an equipment nameplate photo or click a sample fixture in Investigate.
                </p>
              </div>
            </Link>
            <Link
              to="/site-intelligence"
              className="argus-card-hover flex items-start gap-3 rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/50 p-3.5"
            >
              <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-indigo-600 text-xs font-bold text-white">
                2
              </span>
              <div>
                <div className="text-xs font-semibold text-[var(--argus-text)]">
                  Check Records &amp; Site Map
                </div>
                <p className="mt-0.5 text-[11px] leading-relaxed text-[var(--argus-muted)]">
                  ARGUS extracts tags &amp; QR markers, then verifies submittals, zones, and schedules.
                </p>
              </div>
            </Link>
            <Link
              to="/review"
              className="argus-card-hover flex items-start gap-3 rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/50 p-3.5"
            >
              <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-indigo-600 text-xs font-bold text-white">
                3
              </span>
              <div>
                <div className="text-xs font-semibold text-[var(--argus-text)]">
                  Review &amp; Take Action
                </div>
                <p className="mt-0.5 text-[11px] leading-relaxed text-[var(--argus-muted)]">
                  Inspect flagged mismatches or request clearer photos — engineers always stay in control.
                </p>
              </div>
            </Link>
          </div>
        </section>
      ) : null}

      {/* Interactive Pastel KPI Row */}
      <motion.div
        initial="hidden"
        animate="show"
        variants={{
          hidden: {},
          show: { transition: { staggerChildren: 0.04 } },
        }}
        className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4"
      >
        {[
          {
            to: "/equipment",
            tone: "indigo" as const,
            label: "Equipment Tracked",
            value: totalAssets,
            hint: `${context?.locations.length ?? 0} installation zones`,
            icon: <Layers className="h-5 w-5" />,
          },
          {
            to: "/investigate",
            tone: "emerald" as const,
            label: "Verified Against Records",
            value: verifiedCount,
            hint: `Across ${inspections.length} inspection(s)`,
            icon: <CheckCircle2 className="h-5 w-5" />,
          },
          {
            to: "/review",
            tone: "amber" as const,
            label: "Pending Human Review",
            value: openReviewCount,
            hint: "Open & acknowledged items",
            icon: <ShieldAlert className="h-5 w-5" />,
          },
          {
            to: "/findings",
            tone: "rose" as const,
            label: "Recorded Findings",
            value: totalFindings,
            hint: "Across all inspections",
            icon: <AlertTriangle className="h-5 w-5" />,
          },
        ].map((kpi) => (
          <motion.div
            key={kpi.label}
            variants={{
              hidden: { opacity: 0, y: 8 },
              show: { opacity: 1, y: 0, transition: { duration: 0.22, ease: [0.23, 1, 0.32, 1] } },
            }}
          >
            <Link to={kpi.to} className="block">
              <MetricTile
                tone={kpi.tone}
                label={kpi.label}
                value={kpi.value}
                hint={kpi.hint}
                icon={kpi.icon}
              />
            </Link>
          </motion.div>
        ))}
      </motion.div>

      {/* Main Content Grid */}
      <div className="grid gap-5 lg:grid-cols-12">
        {/* Recent Inspections */}
        <SurfaceCard
          title="Recent Site Inspections"
          subtitle="Sorted newest first with plain-language outcomes"
          className="lg:col-span-8"
          action={
            <Link
              to="/investigate"
              className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:text-indigo-700 dark:text-indigo-400"
            >
              New check <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          }
        >
          {sortedInspections.length === 0 ? (
            <EmptyState
              title="No inspections yet"
              description="Upload an equipment photo or run a demo fixture in Investigate to verify site conditions against project records."
              action={
                <Link
                  to="/investigate"
                  className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
                >
                  <Camera className="h-4 w-4" />
                  Launch Investigator
                </Link>
              }
            />
          ) : (
            <div className="divide-y divide-[var(--argus-border)]">
              {sortedInspections.slice(0, 6).map((insp) => {
                const ts = runTimeByInsp.get(insp.inspection_id);
                const needsEvidence = insp.status === "NEEDS_MORE_EVIDENCE";
                return (
                  <div
                    key={insp.inspection_id}
                    className="flex flex-col justify-between gap-2 py-3.5 first:pt-0 last:pb-0 sm:flex-row sm:items-center"
                  >
                    <div className="min-w-0 space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <Link
                          to={`/investigations/${encodeURIComponent(insp.inspection_id)}`}
                          className="text-sm font-semibold text-[var(--argus-text)] hover:text-indigo-600 dark:hover:text-indigo-400"
                        >
                          {insp.matched_asset?.tag_number ?? "Unidentified Equipment"}
                        </Link>
                        <span className="text-xs text-[var(--argus-muted)]">
                          · {humanizeStatus(insp.intent)}
                        </span>
                        <span className="font-mono text-[11px] text-[var(--argus-muted)]">
                          {insp.inspection_id} (v{insp.result_version})
                        </span>
                        {ts ? (
                          <span className="text-[11px] text-[var(--argus-muted)]">
                            · {formatTimestamp(ts)}
                          </span>
                        ) : null}
                      </div>
                      <p className="truncate text-xs text-[var(--argus-muted)]">
                        {summarizeInspectionHuman(insp)}
                      </p>
                    </div>
                    <div className="flex shrink-0 items-center gap-2">
                      <StatusBadge status={insp.status} />
                      {needsEvidence ? (
                        <Link
                          to={`/investigations/${encodeURIComponent(insp.inspection_id)}`}
                          className="rounded-lg border border-indigo-200 bg-indigo-50 px-2.5 py-1 text-[11px] font-semibold text-indigo-700 hover:bg-indigo-100 dark:border-indigo-700 dark:bg-indigo-950/50 dark:text-indigo-300"
                        >
                          Resume
                        </Link>
                      ) : null}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </SurfaceCard>

        {/* Equipment Donut Chart & Quick Workflows */}
        <div className="min-w-0 space-y-5 lg:col-span-4">
          <SurfaceCard
            title="Equipment Mix"
            subtitle="Registered assets by category"
            action={
              <Link
                to="/equipment"
                className="text-xs font-semibold text-indigo-600 hover:text-indigo-700 dark:text-indigo-400"
              >
                View all
              </Link>
            }
          >
            <EquipmentDonutChart categories={categories} total={totalAssets} />
          </SurfaceCard>

          <SurfaceCard title="Quick Workflows">
            <div className="space-y-2 text-xs">
              <Link
                to="/evidence"
                className="flex items-center justify-between rounded-xl border border-[var(--argus-border)] p-3 hover:bg-[var(--argus-subtle)]"
              >
                <span className="flex items-center gap-2 font-medium">
                  <ClipboardList className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
                  Inspect Evidence &amp; Citations
                </span>
                <ArrowRight className="h-3.5 w-3.5 text-[var(--argus-muted)]" />
              </Link>
              <Link
                to="/findings"
                className="flex items-center justify-between rounded-xl border border-[var(--argus-border)] p-3 hover:bg-[var(--argus-subtle)]"
              >
                <span className="flex items-center gap-2 font-medium">
                  <AlertTriangle className="h-4 w-4 text-amber-600 dark:text-amber-400" />
                  Findings Workspace
                </span>
                <ArrowRight className="h-3.5 w-3.5 text-[var(--argus-muted)]" />
              </Link>
            </div>
          </SurfaceCard>
        </div>
      </div>

      <NonClearanceBanner />
    </div>
  );
}
