import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Activity,
  BarChart3,
  Camera,
  CornerDownLeft,
  Database,
  FileSearch,
  GitBranch,
  Layers,
  MapPin,
  Plug,
  Search,
  Settings,
  ShieldAlert,
  Terminal,
} from "lucide-react";
import { useArgus } from "../../context/ArgusContext";
import { humanizeStatus } from "../../utils/labels";

type PaletteGroup = "Pages" | "Inspections" | "Equipment" | "Zones";

interface PaletteItem {
  id: string;
  group: PaletteGroup;
  title: string;
  subtitle: string;
  to: string;
  icon: typeof Activity;
}

const GROUP_FILTERS: Array<"All" | PaletteGroup> = [
  "All",
  "Pages",
  "Inspections",
  "Equipment",
  "Zones",
];

const PAGE_ITEMS: PaletteItem[] = [
  { id: "page-overview", group: "Pages", title: "Overview", subtitle: "Command center & KPIs", to: "/", icon: Activity },
  { id: "page-investigate", group: "Pages", title: "Investigate", subtitle: "Upload site photos & verify", to: "/investigate", icon: Camera },
  { id: "page-evidence", group: "Pages", title: "Evidence", subtitle: "Inspect observations & citations", to: "/evidence", icon: FileSearch },
  { id: "page-site-map", group: "Pages", title: "Site Map", subtitle: "Interactive floor & zone topology", to: "/site-intelligence", icon: MapPin },
  { id: "page-equipment", group: "Pages", title: "Equipment", subtitle: "Registered assets & specs", to: "/equipment", icon: Layers },
  { id: "page-findings", group: "Pages", title: "Findings", subtitle: "Discrepancies & schedule impact", to: "/findings", icon: GitBranch },
  { id: "page-review", group: "Pages", title: "Review Queue", subtitle: "Human-in-the-loop sign-off", to: "/review", icon: ShieldAlert },
  { id: "page-agent", group: "Pages", title: "Agent Activity", subtitle: "Execution traces & tool calls", to: "/agent-console", icon: Terminal },
  { id: "page-eval", group: "Pages", title: "Benchmarks", subtitle: "Evaluation & cost metrics", to: "/evaluation", icon: BarChart3 },
  { id: "page-integrations", group: "Pages", title: "Integrations", subtitle: "MCP server & connectors", to: "/integrations", icon: Plug },
  { id: "page-data", group: "Pages", title: "Project Records", subtitle: "Submittals, POs & schedules", to: "/project-data", icon: Database },
  { id: "page-settings", group: "Pages", title: "Settings", subtitle: "System & model readiness", to: "/settings", icon: Settings },
];

export function CommandPalette({
  open,
  onClose,
}: {
  open: boolean;
  onClose: () => void;
}) {
  const { context, inspections, selectedProjectId } = useArgus();
  const navigate = useNavigate();
  const [query, setQuery] = useState("");
  const [groupFilter, setGroupFilter] = useState<"All" | PaletteGroup>("All");
  const [activeIndex, setActiveIndex] = useState(0);
  const inputRef = useRef<HTMLInputElement | null>(null);
  const listRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (open) {
      setQuery("");
      setGroupFilter("All");
      setActiveIndex(0);
      window.setTimeout(() => inputRef.current?.focus(), 0);
    }
  }, [open]);

  const items = useMemo<PaletteItem[]>(() => {
    const assetItems: PaletteItem[] = (context?.assets ?? []).slice(0, 30).map((a) => ({
      id: `asset-${a.asset_id}`,
      group: "Equipment",
      title: `${a.tag_number} · ${a.name}`,
      subtitle: `${a.category} · ${a.model_number} · Planned: ${a.planned_location_id}`,
      to: `/equipment/${encodeURIComponent(a.asset_id)}`,
      icon: Layers,
    }));

    const inspItems: PaletteItem[] = inspections.slice(0, 20).map((i) => ({
      id: `insp-${i.inspection_id}`,
      group: "Inspections",
      title: `${i.inspection_id} (${i.matched_asset?.tag_number ?? "Unidentified"})`,
      subtitle: `${humanizeStatus(i.status)} · v${i.result_version}`,
      to: `/investigations/${encodeURIComponent(i.inspection_id)}`,
      icon: Camera,
    }));

    const zoneItems: PaletteItem[] = (context?.locations ?? []).slice(0, 25).map((l) => ({
      id: `loc-${l.location_id}`,
      group: "Zones",
      title: `${l.location_id} · ${l.room}`,
      subtitle: `${l.floor}${l.zone ? ` · ${l.zone}` : ""}`,
      to: "/site-intelligence",
      icon: MapPin,
    }));

    return [...PAGE_ITEMS, ...inspItems, ...assetItems, ...zoneItems];
  }, [context, inspections]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return items
      .filter((item) => {
        if (groupFilter !== "All" && item.group !== groupFilter) return false;
        if (!q) return true;
        return (
          item.title.toLowerCase().includes(q) ||
          item.subtitle.toLowerCase().includes(q) ||
          item.group.toLowerCase().includes(q)
        );
      })
      .slice(0, 18);
  }, [items, query, groupFilter]);

  const grouped = useMemo(() => {
    const order: PaletteGroup[] = ["Pages", "Inspections", "Equipment", "Zones"];
    const map = new Map<PaletteGroup, Array<{ item: PaletteItem; flatIdx: number }>>();
    filtered.forEach((item, flatIdx) => {
      const list = map.get(item.group) ?? [];
      list.push({ item, flatIdx });
      map.set(item.group, list);
    });
    return order
      .filter((g) => map.has(g))
      .map((g) => ({ group: g, entries: map.get(g)! }));
  }, [filtered]);

  useEffect(() => {
    if (activeIndex >= filtered.length) {
      setActiveIndex(0);
    }
  }, [filtered.length, activeIndex]);

  useEffect(() => {
    const activeEl = listRef.current?.querySelector(`[data-palette-idx="${activeIndex}"]`);
    activeEl?.scrollIntoView({ block: "nearest" });
  }, [activeIndex]);

  if (!open) return null;

  const handleSelect = (item: PaletteItem) => {
    navigate(item.to);
    onClose();
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Quick navigation search"
      className="fixed inset-0 z-50 flex items-start justify-center bg-slate-950/55 px-4 pt-[10vh] backdrop-blur-sm"
      onClick={onClose}
    >
      <div
        className="w-full max-w-xl overflow-hidden rounded-2xl border border-[var(--argus-border)] bg-[var(--argus-surface)] shadow-2xl ring-1 ring-black/5 dark:ring-white/10"
        onClick={(e) => e.stopPropagation()}
        onKeyDown={(e) => {
          if (e.key === "Escape") {
            e.preventDefault();
            onClose();
          } else if (e.key === "ArrowDown") {
            e.preventDefault();
            setActiveIndex((prev) => (filtered.length === 0 ? 0 : (prev + 1) % filtered.length));
          } else if (e.key === "ArrowUp") {
            e.preventDefault();
            setActiveIndex((prev) =>
              filtered.length === 0 ? 0 : (prev - 1 + filtered.length) % filtered.length,
            );
          } else if (e.key === "Enter" && filtered[activeIndex]) {
            e.preventDefault();
            handleSelect(filtered[activeIndex]);
          }
        }}
      >
        {/* Search Input */}
        <div className="flex items-center gap-3 border-b border-[var(--argus-border)] px-4 py-3.5">
          <Search className="h-4 w-4 shrink-0 text-indigo-500" />
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setActiveIndex(0);
            }}
            placeholder="Jump to asset tag, zone ID, inspection, or page..."
            className="w-full bg-transparent text-sm text-[var(--argus-text)] placeholder:text-[var(--argus-muted)] focus:outline-none"
          />
          {selectedProjectId ? (
            <span className="hidden shrink-0 rounded-md bg-indigo-50 px-2 py-0.5 font-mono text-[10px] font-semibold text-indigo-700 dark:bg-indigo-500/15 dark:text-indigo-300 sm:inline-block">
              {selectedProjectId}
            </span>
          ) : null}
          <kbd className="hidden rounded-md border border-[var(--argus-border)] bg-[var(--argus-subtle)] px-1.5 py-0.5 font-mono text-[10px] text-[var(--argus-muted)] sm:inline-block">
            ESC
          </kbd>
        </div>

        {/* Category Filter Pills */}
        <div className="flex items-center gap-1.5 overflow-x-auto border-b border-[var(--argus-border)] bg-[var(--argus-subtle)]/40 px-3 py-2">
          {GROUP_FILTERS.map((cat) => {
            const active = groupFilter === cat;
            return (
              <button
                key={cat}
                type="button"
                onClick={() => {
                  setGroupFilter(cat);
                  setActiveIndex(0);
                  inputRef.current?.focus();
                }}
                className={`shrink-0 rounded-lg px-2.5 py-1 text-[11px] font-medium transition-colors ${
                  active
                    ? "bg-indigo-600 text-white shadow-xs"
                    : "text-[var(--argus-muted)] hover:bg-[var(--argus-subtle)] hover:text-[var(--argus-text)]"
                }`}
              >
                {cat}
              </button>
            );
          })}
        </div>

        {/* Grouped Results */}
        <div ref={listRef} className="argus-scroll max-h-[48vh] overflow-y-auto p-2">
          {grouped.length === 0 ? (
            <p className="px-3 py-10 text-center text-xs text-[var(--argus-muted)]">
              No matching pages, assets, zones, or inspections.
            </p>
          ) : (
            <div className="space-y-3">
              {grouped.map(({ group, entries }) => (
                <div key={group}>
                  <div className="px-3 pb-1 text-[10px] font-semibold uppercase tracking-wider text-[var(--argus-muted)]">
                    {group}
                  </div>
                  <ul className="space-y-0.5">
                    {entries.map(({ item, flatIdx }) => {
                      const Icon = item.icon;
                      const active = flatIdx === activeIndex;
                      return (
                        <li key={item.id}>
                          <button
                            type="button"
                            data-palette-idx={flatIdx}
                            onMouseEnter={() => setActiveIndex(flatIdx)}
                            onClick={() => handleSelect(item)}
                            className={`flex w-full items-center justify-between gap-3 rounded-xl px-3 py-2 text-left text-xs transition-colors ${
                              active
                                ? "bg-indigo-600/12 text-indigo-950 dark:bg-indigo-500/20 dark:text-indigo-50"
                                : "text-[var(--argus-text)] hover:bg-[var(--argus-subtle)]"
                            }`}
                          >
                            <span className="flex min-w-0 items-center gap-3">
                              <span
                                className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-lg transition-colors ${
                                  active
                                    ? "bg-indigo-600 text-white shadow-xs"
                                    : "bg-[var(--argus-subtle)] text-[var(--argus-muted)]"
                                }`}
                              >
                                <Icon className="h-3.5 w-3.5" />
                              </span>
                              <span className="min-w-0">
                                <span className="block truncate font-semibold">{item.title}</span>
                                <span className="block truncate text-[11px] text-[var(--argus-muted)]">
                                  {item.subtitle}
                                </span>
                              </span>
                            </span>
                            {active ? (
                              <span className="hidden shrink-0 items-center gap-1 rounded-md bg-indigo-600/15 px-2 py-0.5 text-[10px] font-medium text-indigo-700 dark:text-indigo-300 sm:inline-flex">
                                Open <CornerDownLeft className="h-3 w-3" />
                              </span>
                            ) : null}
                          </button>
                        </li>
                      );
                    })}
                  </ul>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Keyboard Footer */}
        <div className="flex items-center justify-between border-t border-[var(--argus-border)] bg-[var(--argus-subtle)]/40 px-4 py-2 text-[11px] text-[var(--argus-muted)]">
          <div className="flex items-center gap-3">
            <span>
              <kbd className="rounded border border-[var(--argus-border)] bg-[var(--argus-surface)] px-1 py-0.5 font-mono text-[10px]">
                ↑↓
              </kbd>{" "}
              Navigate
            </span>
            <span>
              <kbd className="rounded border border-[var(--argus-border)] bg-[var(--argus-surface)] px-1 py-0.5 font-mono text-[10px]">
                ↵
              </kbd>{" "}
              Open
            </span>
          </div>
          <span>{filtered.length} results</span>
        </div>
      </div>
    </div>
  );
}
