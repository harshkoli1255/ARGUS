import { useEffect, useState, type ReactNode } from "react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import {
  Activity,
  BarChart3,
  Camera,
  ChevronLeft,
  ChevronRight,
  Database,
  FileSearch,
  GitBranch,
  Layers,
  MapPin,
  Menu,
  Plug,
  Plus,
  RefreshCw,
  Search,
  Settings,
  ShieldAlert,
  Sparkles,
  Terminal,
  X,
} from "lucide-react";
import { useArgus } from "../../context/ArgusContext";
import { BrandMark, ErrorBanner, SelectField, ThemeToggle } from "../ui/Primitives";
import { CommandPalette } from "./CommandPalette";

const PRIMARY_NAV = [
  { to: "/", label: "Overview", icon: Activity },
  { to: "/investigate", label: "Investigate", icon: Camera },
  { to: "/evidence", label: "Evidence", icon: FileSearch },
  { to: "/site-intelligence", label: "Site Map", icon: MapPin },
  { to: "/equipment", label: "Equipment", icon: Layers },
  { to: "/findings", label: "Findings", icon: GitBranch },
  { to: "/review", label: "Review Queue", icon: ShieldAlert },
];

const PLATFORM_NAV = [
  { to: "/agent-console", label: "Agent Activity", icon: Terminal },
  { to: "/evaluation", label: "Benchmarks", icon: BarChart3 },
  { to: "/integrations", label: "Integrations", icon: Plug },
  { to: "/project-data", label: "Project Records", icon: Database },
  { to: "/settings", label: "Settings", icon: Settings },
];

const MOBILE_BOTTOM_NAV = [
  { to: "/", label: "Overview", icon: Activity },
  { to: "/investigate", label: "Investigate", icon: Camera },
  { to: "/evidence", label: "Evidence", icon: FileSearch },
  { to: "/findings", label: "Findings", icon: GitBranch },
];

export function AppShell({ children }: { children: ReactNode }) {
  const {
    readiness,
    projects,
    selectedProjectId,
    selectProject,
    loading,
    error,
    refreshAll,
    reviewQueue,
  } = useArgus();
  const [collapsed, setCollapsed] = useState<boolean>(() => {
    try {
      return window.localStorage.getItem("argus-sidebar-collapsed") === "true";
    } catch {
      return false;
    }
  });
  const toggleCollapsed = () => {
    setCollapsed((prev) => {
      const next = !prev;
      try {
        window.localStorage.setItem("argus-sidebar-collapsed", String(next));
      } catch {
        // ignore storage errors
      }
      return next;
    });
  };
  const [mobileDrawerOpen, setMobileDrawerOpen] = useState(false);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setPaletteOpen((prev) => !prev);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  const allNav = [...PRIMARY_NAV, ...PLATFORM_NAV];
  const currentNav =
    allNav.find((n) =>
      n.to === "/" ? location.pathname === "/" : location.pathname.startsWith(n.to),
    ) ?? { label: "Workspace" };

  const openReviewCount = reviewQueue.filter((r) => r.status === "OPEN").length;
  const geminiReady = Boolean(readiness?.model_provider?.configured);

  const renderNavItem = ({
    to,
    label,
    icon: Icon,
  }: {
    to: string;
    label: string;
    icon: typeof Activity;
  }) => (
    <NavLink
      key={to}
      to={to}
      end={to === "/"}
      onClick={() => setMobileDrawerOpen(false)}
      className={({ isActive }) =>
        `flex min-h-[40px] items-center ${collapsed ? "justify-center px-2" : "justify-between px-3"} rounded-xl py-2 text-sm font-medium transition ${isActive
          ? "bg-indigo-50 text-indigo-700 dark:bg-indigo-500/15 dark:text-indigo-300"
          : "text-[var(--argus-muted)] hover:bg-[var(--argus-subtle)] hover:text-[var(--argus-text)]"
        }`
      }
    >
      <span className="flex items-center gap-2.5 truncate">
        <Icon className="h-4 w-4 shrink-0" />
        {!collapsed ? <span className="truncate">{label}</span> : null}
      </span>
      {!collapsed && to === "/review" && openReviewCount > 0 ? (
        <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-semibold text-amber-800 dark:bg-amber-500/20 dark:text-amber-300">
          {openReviewCount}
        </span>
      ) : null}
    </NavLink>
  );

  const sidebarContent = (
    <div className="flex h-full flex-col justify-between bg-[var(--argus-sidebar,var(--argus-surface))] text-[var(--argus-text)]">
      <div>
        <div
          className={`flex items-center border-b border-[var(--argus-border)] ${collapsed ? "flex-col justify-center gap-2 px-2 py-3.5" : "justify-between px-4 py-4"
            }`}
        >
          <div className="flex items-center gap-3">
            <BrandMark size={32} />
            {!collapsed ? (
              <div className="min-w-0">
                <div className="font-display text-base font-bold tracking-tight">ARGUS</div>
                <div className="truncate text-[11px] text-[var(--argus-muted)]">
                  Site Intelligence
                </div>
              </div>
            ) : null}
          </div>
          <button
            type="button"
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            onClick={toggleCollapsed}
            className="hidden h-8 w-8 shrink-0 items-center justify-center rounded-lg text-[var(--argus-muted)] hover:bg-[var(--argus-subtle)] hover:text-[var(--argus-text)] lg:inline-flex"
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
        </div>

        <div className="space-y-5 p-3">
          <div>
            {!collapsed ? (
              <p className="mb-1.5 px-3 text-[11px] font-semibold text-[var(--argus-muted)]">
                Field Operations
              </p>
            ) : null}
            <nav aria-label="Primary Navigation" className="space-y-0.5">
              {PRIMARY_NAV.map(renderNavItem)}
            </nav>
          </div>

          <div>
            {!collapsed ? (
              <p className="mb-1.5 px-3 text-[11px] font-semibold text-[var(--argus-muted)]">
                Platform & Governance
              </p>
            ) : null}
            <nav aria-label="Platform Navigation" className="space-y-0.5">
              {PLATFORM_NAV.map(renderNavItem)}
            </nav>
          </div>
        </div>
      </div>

      {!collapsed ? (
        <div className="border-t border-[var(--argus-border)] p-4">
          <div className="rounded-xl bg-[var(--argus-subtle)] p-3 text-xs">
            <div className="flex items-center justify-between font-medium">
              <span className="flex items-center gap-1.5">
                <Sparkles className="h-3.5 w-3.5 text-indigo-600 dark:text-indigo-400" />
                AI Reasoning
              </span>
              <span
                className={`inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-[10px] font-semibold ${geminiReady
                  ? "bg-emerald-100 text-emerald-700 dark:bg-emerald-500/20 dark:text-emerald-300"
                  : "bg-amber-100 text-amber-800 dark:bg-amber-500/20 dark:text-amber-300"
                  }`}
              >
                {geminiReady ? (
                  <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-emerald-500" />
                ) : null}
                {geminiReady ? "Gemini Live" : "Local Mode"}
              </span>
            </div>
            <p className="mt-1 text-[11px] text-[var(--argus-muted)]">
              {readiness?.model_provider?.model_name ?? "Local OCR + QR"}
            </p>
          </div>
        </div>
      ) : null}
    </div>
  );

  return (
    <div className="flex min-h-screen bg-[var(--argus-bg)] text-[var(--argus-text)]">
      {/* Desktop Sidebar */}
      <aside
        className={`hidden shrink-0 border-r border-[var(--argus-border)] transition-all duration-200 lg:block ${collapsed ? "w-[74px]" : "w-64"
          }`}
      >
        <div className="sticky top-0 h-screen overflow-y-auto">{sidebarContent}</div>
      </aside>

      {/* Mobile Slide-Over Drawer */}
      <AnimatePresence>
        {mobileDrawerOpen ? (
          <div className="fixed inset-0 z-50 flex lg:hidden">
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.18 }}
              className="fixed inset-0 bg-slate-900/40 backdrop-blur-xs"
              onClick={() => setMobileDrawerOpen(false)}
            />
            <motion.div
              initial={{ x: "-100%" }}
              animate={{ x: 0 }}
              exit={{ x: "-100%" }}
              transition={{ duration: 0.24, ease: [0.32, 0.72, 0, 1] }}
              className="relative z-10 h-full w-72 max-w-[85vw] border-r border-[var(--argus-border)] bg-[var(--argus-surface)] shadow-xl"
            >
              <button
                type="button"
                aria-label="Close navigation menu"
                onClick={() => setMobileDrawerOpen(false)}
                className="absolute right-3 top-3.5 flex h-9 w-9 items-center justify-center rounded-lg text-[var(--argus-muted)] hover:bg-[var(--argus-subtle)]"
              >
                <X className="h-5 w-5" />
              </button>
              <div className="h-full overflow-y-auto">{sidebarContent}</div>
            </motion.div>
          </div>
        ) : null}
      </AnimatePresence>

      <CommandPalette open={paletteOpen} onClose={() => setPaletteOpen(false)} />

      {/* Main Column */}
      <div className="flex min-w-0 flex-1 flex-col overflow-x-hidden pb-20 lg:pb-0">
        <header className="sticky top-0 z-30 border-b border-[var(--argus-border)] bg-[var(--argus-surface)]/90 backdrop-blur-md">
          <div className="mx-auto flex max-w-[1360px] flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
            <div className="flex items-center gap-3">
              <button
                type="button"
                aria-label="Open navigation menu"
                onClick={() => setMobileDrawerOpen(true)}
                className="flex h-10 w-10 items-center justify-center rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)] text-[var(--argus-text)] lg:hidden"
              >
                <Menu className="h-5 w-5" />
              </button>
              <div>
                <h1 className="font-display text-base font-bold sm:text-lg">{currentNav.label}</h1>
                <p className="hidden text-xs text-[var(--argus-muted)] sm:block">
                  Construction field verification grounded in project records
                </p>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2 sm:gap-2.5">
              <button
                type="button"
                aria-label="Quick search"
                onClick={() => setPaletteOpen(true)}
                className="argus-press hidden h-9 items-center gap-2 rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)] px-3 text-xs text-[var(--argus-muted)] hover:border-indigo-300 hover:text-[var(--argus-text)] md:inline-flex"
              >
                <Search className="h-3.5 w-3.5" />
                <span>Jump...</span>
                <kbd className="rounded border border-[var(--argus-border)] bg-[var(--argus-subtle)] px-1.5 py-0.5 font-mono text-[10px]">
                  ⌘K
                </kbd>
              </button>

              <label className="sr-only" htmlFor="global-project-select">
                Active Project
              </label>
              <SelectField
                id="global-project-select"
                aria-label="Active Project"
                value={selectedProjectId}
                onChange={(e) => selectProject(e.target.value)}
                containerClassName="max-w-[200px] sm:max-w-xs"
              >
                {projects.map((p) => (
                  <option key={p.project_id} value={p.project_id}>
                    {p.project_id} · {p.name}
                  </option>
                ))}
              </SelectField>

              <ThemeToggle />

              <button
                type="button"
                aria-label="Refresh workspace"
                onClick={() => void refreshAll()}
                disabled={loading}
                className="argus-press inline-flex h-9 w-9 items-center justify-center rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)] text-[var(--argus-muted)] hover:text-[var(--argus-text)] disabled:opacity-50"
              >
                <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
              </button>

              <button
                type="button"
                onClick={() => navigate("/investigate")}
                className="argus-press hidden h-9 items-center gap-1.5 rounded-xl bg-indigo-600 px-3.5 text-xs font-semibold text-white shadow-xs hover:bg-indigo-700 sm:inline-flex"
              >
                <Plus className="h-3.5 w-3.5" />
                New Investigation
              </button>
            </div>
          </div>
        </header>

        <main className="mx-auto w-full max-w-[1360px] flex-1 space-y-5 p-4 sm:p-6">
          {error ? <ErrorBanner message={error} onRetry={() => void refreshAll()} /> : null}
          <motion.div
            key={location.pathname}
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.18, ease: [0.23, 1, 0.32, 1] }}
            className="space-y-5"
          >
            {children}
          </motion.div>
        </main>
      </div>

      {/* Mobile Bottom Navigation */}
      <nav
        aria-label="Mobile Navigation"
        className="fixed inset-x-0 bottom-0 z-40 grid grid-cols-5 border-t border-[var(--argus-border)] bg-[var(--argus-surface)]/95 backdrop-blur-md lg:hidden"
      >
        {MOBILE_BOTTOM_NAV.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            className={({ isActive }) =>
              `flex min-h-[56px] flex-col items-center justify-center gap-1 px-1 text-[11px] font-medium ${isActive ? "text-indigo-600 dark:text-indigo-400" : "text-[var(--argus-muted)]"
              }`
            }
          >
            <Icon className="h-5 w-5" />
            <span className="truncate">{label}</span>
          </NavLink>
        ))}
        <button
          type="button"
          onClick={() => setMobileDrawerOpen(true)}
          className="flex min-h-[56px] flex-col items-center justify-center gap-1 px-1 text-[11px] font-medium text-[var(--argus-muted)]"
        >
          <Menu className="h-5 w-5" />
          <span>More</span>
        </button>
      </nav>
    </div>
  );
}
