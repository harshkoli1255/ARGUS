export type ThemeMode = "light" | "dark" | "system";

const THEME_KEY = "argus-theme-mode";

export function getSavedThemeMode(): ThemeMode {
  try {
    const raw = window.localStorage.getItem(THEME_KEY);
    if (raw === "light" || raw === "dark" || raw === "system") return raw;
  } catch {
    // ignore storage errors
  }
  return "light";
}

export function applyThemeMode(mode: ThemeMode): void {
  try {
    window.localStorage.setItem(THEME_KEY, mode);
  } catch {
    // ignore storage errors
  }
  const prefersDark =
    typeof window !== "undefined" &&
    window.matchMedia?.("(prefers-color-scheme: dark)").matches;
  const shouldDark = mode === "dark" || (mode === "system" && prefersDark);
  document.documentElement.classList.toggle("dark", shouldDark);
}

const STATUS_LABELS: Record<string, string> = {
  VERIFIED_AGAINST_RECORDS: "Verified Against Records",
  NEEDS_MORE_EVIDENCE: "More Evidence Needed",
  DISCREPANCY_FOUND: "Discrepancy Found",
  MISMATCH: "Mismatch",
  MATCH: "Match",
  NOT_APPLICABLE: "Not Applicable",
  CRITICAL: "Critical",
  WARNING: "Warning",
  INFO: "Info",
  OPEN: "Open",
  REVIEWED: "Reviewed",
  APPROVED: "Approved",
  REJECTED: "Rejected",
  READY: "Ready",
  COMPLETED: "Completed",
  FAILED: "Failed",
  AWAITING_EVIDENCE: "Awaiting Evidence",
  AWAITING_MORE_EVIDENCE: "Awaiting Evidence",
  AWAITING_HUMAN_REVIEW: "Needs Human Review",
  PARTIAL_OBSERVATION: "Partial Observation",
  STAGED_FOR_INTENT: "Staged (Not Enabled)",
  UNAVAILABLE: "Unavailable",
  OBSERVED: "Observed",
  INFERRED: "Inferred",
  CONFLICT: "Conflict",
  MISSING: "Missing",
};

export function humanizeStatus(raw: string | undefined | null): string {
  if (!raw) return "Unknown";
  const key = raw.toUpperCase();
  if (STATUS_LABELS[key]) return STATUS_LABELS[key];
  return raw
    .replace(/_/g, " ")
    .toLowerCase()
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

export function humanizeFindingTitle(findingId: string, fallbackSummary?: string): string {
  const up = findingId.toUpperCase();
  if (up.includes("LOCATION_MISMATCH")) return "Equipment in the wrong installation zone";
  if (up.includes("SCHEDULE_DEPENDENCY_EXPOSURE")) {
    return "Downstream activities potentially affected";
  }
  if (up.includes("UNRESOLVED_PREREQUISITE")) return "Installation prerequisites incomplete";
  if (up.includes("SPECIFICATION_MISMATCH")) return "Technical specification mismatch";
  if (up.includes("EQUIPMENT_CATEGORY_MISMATCH")) return "Equipment category mismatch";
  if (up.includes("DELIVERY")) return "Delivery quantity discrepancy";
  if (fallbackSummary) {
    return fallbackSummary.length > 64 ? `${fallbackSummary.slice(0, 61)}...` : fallbackSummary;
  }
  return humanizeStatus(findingId);
}

export function formatTimestamp(iso?: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}
