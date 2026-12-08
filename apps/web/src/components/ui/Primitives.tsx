import { useEffect, useRef, useState, type ReactNode, type SelectHTMLAttributes } from "react";
import { animate, useReducedMotion } from "framer-motion";
import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  Clock,
  HelpCircle,
  Monitor,
  Moon,
  ShieldAlert,
  Sun,
  XCircle,
} from "lucide-react";
import {
  applyThemeMode,
  getSavedThemeMode,
  humanizeStatus,
  type ThemeMode,
} from "../../utils/labels";

export function BrandMark({ size = 32 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      fill="none"
      aria-hidden="true"
      className="shrink-0"
    >
      <rect width="64" height="64" rx="16" fill="#4F46E5" />
      <path d="M32 14L48 48H40.5L36.8 39.5H27.2L23.5 48H16L32 14Z" fill="#FFFFFF" />
      <path d="M29.6 33.5H34.4L32 27.6L29.6 33.5Z" fill="#4F46E5" />
      <circle cx="48" cy="16" r="4" fill="#A5B4FC" />
    </svg>
  );
}

export function StatusBadge({
  status,
  rawTitle,
}: {
  status: string;
  rawTitle?: string;
}) {
  const up = status.toUpperCase();
  const label = humanizeStatus(status);

  if (
    up.includes("VERIFIED") ||
    up === "COMPLETED" ||
    up === "MATCH" ||
    up === "READY" ||
    up === "REVIEWED" ||
    up === "APPROVED"
  ) {
    return (
      <span
        title={rawTitle ?? status}
        className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-medium text-emerald-700 ring-1 ring-inset ring-emerald-600/20 dark:bg-emerald-500/15 dark:text-emerald-300 dark:ring-emerald-500/30"
      >
        <CheckCircle2 className="h-3.5 w-3.5 shrink-0" />
        <span>{label}</span>
      </span>
    );
  }
  if (
    up.includes("MISMATCH") ||
    up.includes("DISCREPANCY") ||
    up === "FAILED" ||
    up === "CONFLICT" ||
    up === "CRITICAL" ||
    up === "REJECTED"
  ) {
    return (
      <span
        title={rawTitle ?? status}
        className="inline-flex items-center gap-1.5 rounded-full bg-rose-50 px-2.5 py-0.5 text-xs font-medium text-rose-700 ring-1 ring-inset ring-rose-600/20 dark:bg-rose-500/15 dark:text-rose-300 dark:ring-rose-500/30"
      >
        <XCircle className="h-3.5 w-3.5 shrink-0" />
        <span>{label}</span>
      </span>
    );
  }
  if (
    up.includes("AWAITING") ||
    up.includes("NEEDS_MORE") ||
    up.includes("HUMAN_REVIEW") ||
    up === "OPEN" ||
    up === "WARNING" ||
    up === "PARTIAL_OBSERVATION" ||
    up === "INFERRED"
  ) {
    return (
      <span
        title={rawTitle ?? status}
        className="inline-flex items-center gap-1.5 rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-medium text-amber-800 ring-1 ring-inset ring-amber-600/20 dark:bg-amber-500/15 dark:text-amber-300 dark:ring-amber-500/30"
      >
        <Clock className="h-3.5 w-3.5 shrink-0" />
        <span>{label}</span>
      </span>
    );
  }
  return (
    <span
      title={rawTitle ?? status}
      className="inline-flex items-center gap-1.5 rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700 ring-1 ring-inset ring-slate-600/15 dark:bg-slate-800 dark:text-slate-300 dark:ring-slate-600/40"
    >
      <HelpCircle className="h-3.5 w-3.5 shrink-0" />
      <span>{label}</span>
    </span>
  );
}

export function SurfaceCard({
  title,
  subtitle,
  action,
  children,
  className = "",
}: {
  title?: string;
  subtitle?: string;
  action?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section className={`argus-card min-w-0 rounded-2xl p-5 sm:p-6 ${className}`}>
      {title || action ? (
        <div className="mb-4 flex flex-wrap items-start justify-between gap-3 border-b border-[var(--argus-border)] pb-3.5">
          <div>
            {title ? (
              <h2 className="text-base font-semibold text-[var(--argus-text)]">{title}</h2>
            ) : null}
            {subtitle ? (
              <p className="mt-0.5 text-xs text-[var(--argus-muted)]">{subtitle}</p>
            ) : null}
          </div>
          {action}
        </div>
      ) : null}
      {children}
    </section>
  );
}

export type PastelTone = "indigo" | "emerald" | "amber" | "rose" | "sky" | "neutral";

const TONE_MAP: Record<PastelTone, string> = {
  indigo:
    "bg-[#EEF2FF] border-indigo-200/70 text-indigo-950 dark:bg-indigo-950/40 dark:border-indigo-800/50 dark:text-indigo-100",
  emerald:
    "bg-[#ECFDF5] border-emerald-200/70 text-emerald-950 dark:bg-emerald-950/40 dark:border-emerald-800/50 dark:text-emerald-100",
  amber:
    "bg-[#FFFBEB] border-amber-200/80 text-amber-950 dark:bg-amber-950/40 dark:border-amber-800/50 dark:text-amber-100",
  rose:
    "bg-[#FFF1F2] border-rose-200/70 text-rose-950 dark:bg-rose-950/40 dark:border-rose-800/50 dark:text-rose-100",
  sky:
    "bg-[#F0F9FF] border-sky-200/70 text-sky-950 dark:bg-sky-950/40 dark:border-sky-800/50 dark:text-sky-100",
  neutral: "argus-card text-[var(--argus-text)]",
};

const ICON_BG_MAP: Record<PastelTone, string> = {
  indigo: "bg-indigo-600 text-white",
  emerald: "bg-emerald-600 text-white",
  amber: "bg-amber-500 text-white",
  rose: "bg-rose-600 text-white",
  sky: "bg-sky-600 text-white",
  neutral: "bg-slate-900 text-white dark:bg-slate-700",
};

export function AnimatedNumber({ value }: { value: number }) {
  const prefersReduced = useReducedMotion();
  const [display, setDisplay] = useState(value);
  const prevRef = useRef(value);

  useEffect(() => {
    if (prefersReduced) {
      setDisplay(value);
      prevRef.current = value;
      return;
    }
    const start = prevRef.current;
    prevRef.current = value;
    const controls = animate(start, value, {
      duration: 0.45,
      ease: [0.23, 1, 0.32, 1],
      onUpdate: (latest) => setDisplay(Math.round(latest)),
    });
    return () => controls.stop();
  }, [value, prefersReduced]);

  return <>{display}</>;
}

export function MetricTile({
  label,
  value,
  hint,
  icon,
  tone = "neutral",
}: {
  label: string;
  value: string | number;
  hint?: string;
  icon?: ReactNode;
  tone?: PastelTone;
}) {
  return (
    <div className={`argus-card-hover rounded-2xl border p-4 sm:p-5 ${TONE_MAP[tone]}`}>
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-xs font-medium opacity-80">{label}</p>
          <p className="font-display mt-1.5 text-2xl font-bold tracking-tight tabular-nums sm:text-3xl">
            {typeof value === "number" ? <AnimatedNumber value={value} /> : value}
          </p>
          {hint ? <p className="mt-1 text-xs opacity-75">{hint}</p> : null}
        </div>
        {icon ? (
          <div
            className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl shadow-xs ${ICON_BG_MAP[tone]}`}
          >
            {icon}
          </div>
        ) : null}
      </div>
    </div>
  );
}

export function NonClearanceBanner({
  disclaimer,
  installationApproved = false,
}: {
  disclaimer?: string;
  installationApproved?: boolean;
}) {
  return (
    <div className="flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50/90 px-4 py-3 text-xs text-amber-950 dark:border-amber-500/30 dark:bg-amber-950/30 dark:text-amber-200">
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600 dark:text-amber-400" />
      <div className="leading-relaxed">
        <span className="font-semibold">
          {disclaimer ??
            "Verified against project records only — this is not an engineering or safe-to-install clearance."}
        </span>{" "}
        <span className="font-mono text-[11px] opacity-80">
          (installation_approved={String(installationApproved)})
        </span>
      </div>
    </div>
  );
}

export function ErrorBanner({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div
      role="alert"
      className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-rose-200 bg-rose-50 p-4 text-xs text-rose-900 dark:border-rose-500/40 dark:bg-rose-950/40 dark:text-rose-200"
    >
      <div className="flex items-start gap-2.5">
        <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-rose-600 dark:text-rose-400" />
        <div>
          <p className="font-semibold">Unable to complete request</p>
          <p className="mt-0.5 opacity-85">{message}</p>
        </div>
      </div>
      {onRetry ? (
        <button
          type="button"
          onClick={onRetry}
          className="argus-press rounded-lg border border-rose-300 bg-white px-3 py-1.5 font-medium text-rose-800 hover:bg-rose-100 dark:border-rose-500/40 dark:bg-rose-900/50 dark:text-rose-100"
        >
          Retry
        </button>
      ) : null}
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-[var(--argus-border)] bg-[var(--argus-subtle)]/60 px-6 py-10 text-center">
      <p className="text-sm font-semibold text-[var(--argus-text)]">{title}</p>
      <p className="mt-1 max-w-md text-xs leading-relaxed text-[var(--argus-muted)]">
        {description}
      </p>
      {action ? <div className="mt-4">{action}</div> : null}
    </div>
  );
}

export function StepProgress({
  steps,
  activeIndex,
  onStepClick,
}: {
  steps: { id: string; title: string; subtitle?: string }[];
  activeIndex: number;
  onStepClick?: (index: number) => void;
}) {
  return (
    <ol className="grid grid-cols-2 gap-2 sm:grid-cols-4 sm:gap-3" aria-label="Investigation steps">
      {steps.map((step, idx) => {
        const done = idx < activeIndex;
        const current = idx === activeIndex;
        return (
          <li key={step.id}>
            <button
              type="button"
              onClick={() => onStepClick?.(idx)}
              disabled={!onStepClick || idx > activeIndex}
              className={`flex w-full items-center gap-2.5 rounded-xl border px-3 py-2.5 text-left transition ${current
                ? "border-indigo-500 bg-indigo-50/90 text-indigo-950 shadow-xs dark:border-indigo-400 dark:bg-indigo-950/50 dark:text-indigo-100"
                : done
                  ? "border-emerald-200 bg-emerald-50/60 text-emerald-900 dark:border-emerald-800/50 dark:bg-emerald-950/30 dark:text-emerald-200"
                  : "border-[var(--argus-border)] bg-[var(--argus-surface)] text-[var(--argus-muted)] opacity-75"
                }`}
            >
              <span
                className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-bold ${current
                  ? "bg-indigo-600 text-white"
                  : done
                    ? "bg-emerald-600 text-white"
                    : "bg-[var(--argus-subtle)] text-[var(--argus-muted)]"
                  }`}
              >
                {done ? "✓" : idx + 1}
              </span>
              <span className="min-w-0">
                <span className="block truncate text-xs font-semibold">{step.title}</span>
                {step.subtitle ? (
                  <span className="block truncate text-[11px] opacity-75">{step.subtitle}</span>
                ) : null}
              </span>
            </button>
          </li>
        );
      })}
    </ol>
  );
}

export function ThemeToggle() {
  const [mode, setMode] = useState<ThemeMode>(() => getSavedThemeMode());

  useEffect(() => {
    applyThemeMode(mode);
  }, [mode]);

  const options: { value: ThemeMode; label: string; icon: typeof Sun }[] = [
    { value: "light", label: "Light theme", icon: Sun },
    { value: "dark", label: "Dark theme", icon: Moon },
    { value: "system", label: "System theme", icon: Monitor },
  ];

  return (
    <div
      role="group"
      aria-label="Theme appearance"
      className="inline-flex items-center rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)] p-0.5"
    >
      {options.map(({ value, label, icon: Icon }) => {
        const active = mode === value;
        return (
          <button
            key={value}
            type="button"
            aria-label={label}
            aria-pressed={active}
            onClick={() => setMode(value)}
            className={`inline-flex h-8 w-8 items-center justify-center rounded-lg transition ${active
              ? "bg-[var(--argus-surface)] text-indigo-600 shadow-xs dark:text-indigo-300"
              : "text-[var(--argus-muted)] hover:text-[var(--argus-text)]"
              }`}
          >
            <Icon className="h-3.5 w-3.5" />
          </button>
        );
      })}
    </div>
  );
}

export function SelectField({
  containerClassName = "",
  className = "",
  children,
  ...props
}: SelectHTMLAttributes<HTMLSelectElement> & {
  containerClassName?: string;
}) {
  return (
    <div className={`relative ${containerClassName}`}>
      <select
        {...props}
        className={`h-9 w-full appearance-none truncate rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)] pl-4 pr-10 text-xs font-medium text-[var(--argus-text)] transition hover:border-indigo-300 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 disabled:cursor-not-allowed disabled:opacity-50 dark:hover:border-indigo-500/50 ${className}`}
      >
        {children}
      </select>
      <ChevronDown
        aria-hidden="true"
        className="pointer-events-none absolute right-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--argus-muted)]"
      />
    </div>
  );
}
