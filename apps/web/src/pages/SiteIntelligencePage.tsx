import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  Archive,
  Box,
  Cpu,
  ExternalLink,
  Eye,
  Fan,
  Layers,
  MapPin,
  Maximize2,
  Minimize2,
  Package,
  QrCode,
  RotateCcw,
  Search,
  Server,
  Snowflake,
  Wind,
  Zap,
  ZoomIn,
  ZoomOut,
} from "lucide-react";
import { argusApi } from "../api/client";
import { useArgus } from "../context/ArgusContext";
import { EmptyState, StatusBadge, SurfaceCard } from "../components/ui/Primitives";
import {
  classifyZoneCategory,
  LogicalZoneMap,
  ZONE_STYLES,
  type ZoneCategory,
} from "../components/site/LogicalZoneMap";
import { SourcePlanModal } from "../components/site/SourcePlanModal";
import type { SiteLocation } from "../types/argus";

function useIsDarkTheme(): boolean {
  const [isDark, setIsDark] = useState<boolean>(() =>
    typeof document !== "undefined"
      ? document.documentElement.classList.contains("dark")
      : false,
  );

  useEffect(() => {
    const el = document.documentElement;
    const sync = () => setIsDark(el.classList.contains("dark"));
    sync();
    const obs = new MutationObserver(sync);
    obs.observe(el, { attributes: true, attributeFilter: ["class"] });
    return () => obs.disconnect();
  }, []);

  return isDark;
}

function buildFloorLabel(floor: string, floorLocations: SiteLocation[]): string {
  const rooms = floorLocations.map((l) => l.room).filter(Boolean);
  const zones = floorLocations.map((l) => l.zone).filter((z): z is string => Boolean(z));
  const combined = `${rooms.join(" ")} ${zones.join(" ")}`.toLowerCase();

  if (combined.includes("logistics") || combined.includes("warehouse")) {
    return `${floor} — Logistics & Receiving`;
  }
  if (combined.includes("loading dock") && combined.includes("central plant")) {
    return `${floor} — Receiving & Central Plant`;
  }
  if (combined.includes("data hall") || combined.includes("crah")) {
    return `${floor} — Data Hall & Cooling`;
  }
  if (combined.includes("switchgear") || combined.includes("ups room")) {
    return `${floor} — Electrical & UPS`;
  }
  if (combined.includes("essential power") || combined.includes("surgical hvac")) {
    return `${floor} — Essential Power & HVAC`;
  }
  if (combined.includes("chiller plant") || combined.includes("pump room")) {
    return `${floor} — Mechanical & Plant`;
  }
  const summary = rooms.slice(0, 2).join(" & ");
  return summary ? `${floor} — ${summary}` : floor;
}

function ZoneCategoryIcon({ category, className = "h-4 w-4" }: { category: ZoneCategory; className?: string }) {
  switch (category) {
    case "receiving":
      return <Package className={className} />;
    case "storage":
      return <Archive className={className} />;
    case "staging":
      return <Layers className={className} />;
    case "electrical":
      return <Zap className={className} />;
    case "discrepancy":
      return <AlertTriangle className={className} />;
    default:
      return <Fan className={className} />;
  }
}

function EquipmentCategoryIcon({ category }: { category: string }) {
  const c = category.toLowerCase();
  if (c.includes("chiller")) return <Snowflake className="h-4 w-4 text-sky-600 dark:text-sky-400" />;
  if (c.includes("pump")) return <Wind className="h-4 w-4 text-cyan-600 dark:text-cyan-400" />;
  if (c.includes("ups") || c.includes("switchgear") || c.includes("transformer") || c.includes("distribution")) {
    return <Zap className="h-4 w-4 text-blue-600 dark:text-blue-400" />;
  }
  if (c.includes("server") || c.includes("rack")) {
    return <Server className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />;
  }
  if (c.includes("crah")) return <Cpu className="h-4 w-4 text-teal-600 dark:text-teal-400" />;
  return <Box className="h-4 w-4 text-slate-600 dark:text-slate-400" />;
}

export function SiteIntelligencePage() {
  const { context, inspections, selectedProjectId } = useArgus();
  const isDark = useIsDarkTheme();

  const [floorplans, setFloorplans] = useState<string[]>([]);
  const [selectedSourcePlan, setSelectedSourcePlan] = useState<string>("");
  const [sourceSvgContent, setSourceSvgContent] = useState<string>("");
  const [sourceModalOpen, setSourceModalOpen] = useState<boolean>(false);

  const [selectedFloor, setSelectedFloor] = useState<string>("");
  const [selectedZoneId, setSelectedZoneId] = useState<string>("");
  const [search, setSearch] = useState<string>("");
  const [zoom, setZoom] = useState<number>(1);
  const [isFullscreen, setIsFullscreen] = useState<boolean>(false);

  // Derive floors dynamically from structured project locations
  const floors = useMemo(() => {
    const allLocs = context?.locations ?? [];
    const grouped = new Map<string, SiteLocation[]>();
    for (const loc of allLocs) {
      const list = grouped.get(loc.floor) ?? [];
      list.push(loc);
      grouped.set(loc.floor, list);
    }
    return Array.from(grouped.entries()).map(([floor, locs]) => ({
      floor,
      label: buildFloorLabel(floor, locs),
      locations: locs,
    }));
  }, [context?.locations]);

  // Reset floor & zone when project changes
  useEffect(() => {
    setSearch("");
    setZoom(1);
    setIsFullscreen(false);
    setSelectedFloor(floors[0]?.floor ?? "");
    setSelectedZoneId(floors[0]?.locations[0]?.location_id ?? "");
  }, [selectedProjectId, floors]);

  // Load authoritative source SVG filenames for "View Source Plan"
  useEffect(() => {
    if (!selectedProjectId) return;
    setFloorplans([]);
    setSelectedSourcePlan("");
    setSourceSvgContent("");
    void argusApi
      .listFloorplans(selectedProjectId)
      .then((res) => {
        const list = res.floorplans ?? [];
        setFloorplans(list);
        setSelectedSourcePlan(list[0] ?? "");
      })
      .catch(() => setFloorplans([]));
  }, [selectedProjectId]);

  // Match source SVG filename to selected floor when opening modal
  useEffect(() => {
    if (!floorplans.length || !selectedFloor) return;
    const numMatch = selectedFloor.match(/\d+/);
    if (numMatch) {
      const token = `floor_${numMatch[0]}`;
      const matched = floorplans.find((fp) => fp.toLowerCase().includes(token));
      if (matched) setSelectedSourcePlan(matched);
    }
  }, [selectedFloor, floorplans]);

  useEffect(() => {
    if (!selectedProjectId || !selectedSourcePlan || !sourceModalOpen) return;
    void argusApi
      .getFloorplanSvg(selectedProjectId, selectedSourcePlan)
      .then((svg) => setSourceSvgContent(svg))
      .catch(() => setSourceSvgContent(""));
  }, [selectedProjectId, selectedSourcePlan, sourceModalOpen]);

  const activeFloorObj =
    floors.find((f) => f.floor === selectedFloor) ?? floors[0] ?? null;
  const floorLocations = activeFloorObj?.locations ?? [];

  // Directory search: searches current floor or all floors when query is entered
  const directoryLocations = useMemo(() => {
    const allLocs = context?.locations ?? [];
    if (!search.trim()) return floorLocations;
    const q = search.toLowerCase();
    return allLocs.filter(
      (loc) =>
        loc.location_id.toLowerCase().includes(q) ||
        loc.room.toLowerCase().includes(q) ||
        (loc.zone ?? "").toLowerCase().includes(q) ||
        loc.floor.toLowerCase().includes(q) ||
        (loc.marker_code ?? "").toLowerCase().includes(q),
    );
  }, [context?.locations, floorLocations, search]);

  const activeZone =
    (context?.locations ?? []).find((l) => l.location_id === selectedZoneId) ??
    floorLocations[0] ??
    null;

  const handleSelectFloor = (floorName: string) => {
    setSelectedFloor(floorName);
    setZoom(1);
    const nextFloor = floors.find((f) => f.floor === floorName);
    if (nextFloor?.locations[0]) {
      setSelectedZoneId(nextFloor.locations[0].location_id);
    }
  };

  const handleSelectZoneFromDirectory = (loc: SiteLocation) => {
    setSelectedZoneId(loc.location_id);
    if (loc.floor !== selectedFloor) {
      setSelectedFloor(loc.floor);
    }
  };

  const plannedAssets = useMemo(
    () =>
      (context?.assets ?? []).filter(
        (a) => activeZone && a.planned_location_id === activeZone.location_id,
      ),
    [context?.assets, activeZone],
  );

  const zoneDiscrepancies = useMemo(
    () =>
      inspections.filter(
        (i) =>
          activeZone &&
          i.spatial_verification?.status === "MISMATCH" &&
          (i.spatial_verification.observed_location_id === activeZone.location_id ||
            i.spatial_verification.planned_location_id === activeZone.location_id),
      ),
    [inspections, activeZone],
  );

  const historicalZoneObservations = useMemo(
    () =>
      inspections.filter(
        (i) =>
          activeZone &&
          i.spatial_verification?.observed_location_id === activeZone.location_id,
      ),
    [inspections, activeZone],
  );

  const mapContainerClass = isFullscreen
    ? "fixed inset-4 z-40 overflow-auto rounded-2xl border border-[var(--argus-border)] bg-[var(--argus-surface)] p-5 shadow-2xl"
    : "lg:col-span-8";

  return (
    <div className="space-y-5">
      {/* Segmented Floor Selector */}
      {floors.length > 0 ? (
        <div
          role="tablist"
          aria-label="Floor Selector"
          className="flex items-center gap-2 overflow-x-auto pb-1"
        >
          {floors.map((f) => {
            const active = activeFloorObj?.floor === f.floor;
            return (
              <button
                key={f.floor}
                type="button"
                role="tab"
                aria-selected={active}
                onClick={() => handleSelectFloor(f.floor)}
                className={`argus-press shrink-0 rounded-xl border px-3.5 py-2 text-xs font-semibold transition ${
                  active
                    ? "border-indigo-600 bg-indigo-600 text-white shadow-xs dark:border-indigo-500 dark:bg-indigo-500"
                    : "border-[var(--argus-border)] bg-[var(--argus-surface)] text-[var(--argus-text)] hover:bg-[var(--argus-subtle)]"
                }`}
              >
                {f.label}
              </button>
            );
          })}
        </div>
      ) : null}

      <div className="grid gap-5 lg:grid-cols-12">
        {/* Left: Interactive Logical Zone Map */}
        <SurfaceCard
          title="Logical Zone Map"
          subtitle="Interactive Concept C visualization derived from verified project records"
          className={mapContainerClass}
          action={
            <div className="flex flex-wrap items-center gap-1.5">
              <button
                type="button"
                title="Zoom out"
                aria-label="Zoom out map"
                onClick={() => setZoom((z) => Math.max(0.7, Number((z - 0.15).toFixed(2))))}
                className="argus-press flex h-9 w-9 items-center justify-center rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)] text-[var(--argus-muted)] hover:text-[var(--argus-text)]"
              >
                <ZoomOut className="h-4 w-4" />
              </button>
              <button
                type="button"
                title="Zoom in"
                aria-label="Zoom in map"
                onClick={() => setZoom((z) => Math.min(1.75, Number((z + 0.15).toFixed(2))))}
                className="argus-press flex h-9 w-9 items-center justify-center rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)] text-[var(--argus-muted)] hover:text-[var(--argus-text)]"
              >
                <ZoomIn className="h-4 w-4" />
              </button>
              <button
                type="button"
                title="Reset & fit to view"
                aria-label="Reset map zoom"
                onClick={() => setZoom(1)}
                className="argus-press flex h-9 items-center gap-1.5 rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)] px-2.5 text-xs font-medium text-[var(--argus-muted)] hover:text-[var(--argus-text)]"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                <span className="hidden sm:inline">Fit</span>
              </button>
              <button
                type="button"
                title={isFullscreen ? "Exit fullscreen" : "Fullscreen map"}
                aria-label={isFullscreen ? "Exit fullscreen" : "Fullscreen map"}
                onClick={() => setIsFullscreen((v) => !v)}
                className="argus-press flex h-9 w-9 items-center justify-center rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)] text-[var(--argus-muted)] hover:text-[var(--argus-text)]"
              >
                {isFullscreen ? (
                  <Minimize2 className="h-4 w-4" />
                ) : (
                  <Maximize2 className="h-4 w-4" />
                )}
              </button>
              {floorplans.length > 0 ? (
                <button
                  type="button"
                  title="Inspect original authoritative SVG source document"
                  onClick={() => setSourceModalOpen(true)}
                  className="argus-press inline-flex h-9 items-center gap-1.5 rounded-xl border border-indigo-200 bg-indigo-50 px-3 text-xs font-semibold text-indigo-700 hover:bg-indigo-100 dark:border-indigo-700 dark:bg-indigo-950/50 dark:text-indigo-300"
                >
                  <Eye className="h-3.5 w-3.5" />
                  View Source Plan
                </button>
              ) : null}
            </div>
          }
        >
          {floorLocations.length === 0 ? (
            <EmptyState
              title="No locations on this floor"
              description="Select another floor or project to inspect logical zone associations."
            />
          ) : (
            <div className="space-y-3">
              <LogicalZoneMap
                floorLabel={activeFloorObj?.label ?? "Site Floor"}
                locations={floorLocations}
                assets={context?.assets ?? []}
                inspections={inspections}
                selectedZoneId={activeZone?.location_id ?? ""}
                onSelectZone={setSelectedZoneId}
                zoom={zoom}
                isDark={isDark}
              />

              {/* Compact Zone Palette Legend */}
              <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-[var(--argus-muted)]">
                <div className="flex flex-wrap items-center gap-2">
                  {(
                    ["receiving", "storage", "staging", "electrical", "mechanical", "discrepancy"] as ZoneCategory[]
                  ).map((cat) => {
                    const st = ZONE_STYLES[cat];
                    return (
                      <span
                        key={cat}
                        className="inline-flex items-center gap-1.5 rounded-full border border-[var(--argus-border)] bg-[var(--argus-surface)] px-2.5 py-0.5"
                      >
                        <span
                          className="h-2.5 w-2.5 rounded-full border"
                          style={{
                            backgroundColor: isDark ? st.darkFill : st.lightFill,
                            borderColor: isDark ? st.darkBorder : st.lightBorder,
                          }}
                        />
                        <span>{st.label}</span>
                      </span>
                    );
                  })}
                </div>
                <span className="font-medium">
                  Zoom: {Math.round(zoom * 100)}%
                </span>
              </div>
            </div>
          )}
        </SurfaceCard>

        {/* Right: Zone & Marker Directory + Selected Zone Details */}
        <div className="min-w-0 space-y-5 lg:col-span-4">
          <SurfaceCard
            title="Zone & Marker Directory"
            subtitle={`${directoryLocations.length} zone(s) ${search.trim() ? "matching filter" : `on ${activeFloorObj?.floor ?? "floor"}`}`}
          >
            <div className="space-y-3 text-xs">
              <div className="relative">
                <Search className="absolute left-3 top-2.5 h-4 w-4 text-[var(--argus-muted)]" />
                <input
                  type="text"
                  aria-label="Search zones"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search room, ID, floor, or QR..."
                  className="h-9 w-full rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)] py-1.5 pl-9 pr-3 text-[var(--argus-text)] focus:border-indigo-500 focus:outline-none"
                />
              </div>

              {directoryLocations.length === 0 ? (
                <EmptyState
                  title="No matching zones"
                  description="Clear your search filter or switch floors."
                />
              ) : (
                <div className="space-y-2">
                  {directoryLocations.map((loc) => {
                    const zoneAssetsCount = (context?.assets ?? []).filter(
                      (a) => a.planned_location_id === loc.location_id,
                    ).length;
                    const hasMismatch = inspections.some(
                      (i) =>
                        i.spatial_verification?.status === "MISMATCH" &&
                        (i.spatial_verification.observed_location_id === loc.location_id ||
                          i.spatial_verification.planned_location_id === loc.location_id),
                    );
                    const cat = classifyZoneCategory(loc, hasMismatch);
                    const st = ZONE_STYLES[cat];
                    const selected = activeZone?.location_id === loc.location_id;

                    return (
                      <button
                        key={loc.location_id}
                        type="button"
                        onClick={() => handleSelectZoneFromDirectory(loc)}
                        className={`argus-press w-full rounded-xl border p-3 text-left transition ${
                          selected
                            ? "border-indigo-500 bg-indigo-50/70 ring-2 ring-indigo-500/20 dark:border-indigo-400 dark:bg-indigo-950/40"
                            : "border-[var(--argus-border)] bg-[var(--argus-surface)] hover:bg-[var(--argus-subtle)]/60"
                        }`}
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div className="flex items-center gap-2.5 min-w-0">
                            <span
                              className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border"
                              style={{
                                backgroundColor: isDark ? st.darkFill : st.lightFill,
                                borderColor: isDark ? st.darkBorder : st.lightBorder,
                                color: isDark ? st.darkText : st.lightText,
                              }}
                            >
                              <ZoneCategoryIcon category={cat} />
                            </span>
                            <div className="min-w-0">
                              <div className="truncate font-semibold text-[var(--argus-text)]">
                                {loc.room}
                              </div>
                              <div className="truncate text-[11px] text-[var(--argus-muted)]">
                                {loc.floor} · {loc.location_id}
                              </div>
                            </div>
                          </div>
                          <span className="shrink-0 rounded-full bg-[var(--argus-subtle)] px-2 py-0.5 text-[11px] font-semibold text-[var(--argus-text)]">
                            {zoneAssetsCount}
                          </span>
                        </div>

                        <div className="mt-2 flex flex-wrap items-center justify-between gap-1.5">
                          <span className="inline-flex items-center gap-1 font-mono text-[11px] text-[var(--argus-muted)]">
                            <QrCode className="h-3 w-3" />
                            {loc.marker_code ?? "No QR"}
                          </span>
                          {hasMismatch ? (
                            <span className="rounded-full bg-rose-100 px-2 py-0.5 text-[10px] font-semibold text-rose-700 dark:bg-rose-500/20 dark:text-rose-300">
                              Discrepancy
                            </span>
                          ) : null}
                        </div>
                      </button>
                    );
                  })}
                </div>
              )}
            </div>
          </SurfaceCard>

          {/* Selected Zone Details Panel */}
          {activeZone ? (
            <SurfaceCard
              title={activeZone.room}
              subtitle={`${activeZone.building} · ${activeZone.floor}${activeZone.zone ? ` · ${activeZone.zone}` : ""}`}
              action={
                <span className="rounded-lg bg-indigo-50 px-2.5 py-1 font-mono text-[11px] font-semibold text-indigo-700 dark:bg-indigo-500/15 dark:text-indigo-300">
                  {activeZone.location_id}
                </span>
              }
            >
              <div className="space-y-4 text-xs">
                <div className="flex flex-wrap items-center gap-2 rounded-xl bg-[var(--argus-subtle)]/70 px-3 py-2">
                  <MapPin className="h-3.5 w-3.5 text-indigo-600 dark:text-indigo-400" />
                  <span className="text-[var(--argus-muted)]">QR Marker:</span>
                  <span className="font-mono font-semibold text-[var(--argus-text)]">
                    {activeZone.marker_code ?? "None assigned"}
                  </span>
                </div>

                {/* Discrepancy Alerts */}
                {zoneDiscrepancies.length > 0 ? (
                  <div className="space-y-2">
                    <div className="font-semibold text-rose-700 dark:text-rose-300">
                      Confirmed Location Discrepancies ({zoneDiscrepancies.length})
                    </div>
                    {zoneDiscrepancies.map((insp) => (
                      <div
                        key={insp.inspection_id}
                        className="rounded-xl border border-rose-200 bg-rose-50/80 p-3 dark:border-rose-500/35 dark:bg-rose-950/30"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-mono font-semibold text-rose-700 dark:text-rose-300">
                            {insp.matched_asset?.tag_number ?? insp.inspection_id}
                          </span>
                          <StatusBadge status={insp.status} />
                        </div>
                        <p className="mt-1 text-[var(--argus-text)]">
                          Observed in{" "}
                          <span className="font-mono font-semibold">
                            {insp.spatial_verification?.observed_location_id ?? "Unknown"}
                          </span>{" "}
                          · Expected in{" "}
                          <span className="font-mono font-semibold">
                            {insp.spatial_verification?.planned_location_id ?? "Unknown"}
                          </span>
                        </p>
                        <Link
                          to={`/investigations/${encodeURIComponent(insp.inspection_id)}`}
                          className="mt-1.5 inline-flex items-center gap-1 font-semibold text-indigo-600 hover:underline dark:text-indigo-400"
                        >
                          Inspect {insp.inspection_id}
                          <ExternalLink className="h-3 w-3" />
                        </Link>
                      </div>
                    ))}
                  </div>
                ) : null}

                {/* Planned Equipment List */}
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-[var(--argus-text)]">
                      Planned Equipment ({plannedAssets.length})
                    </span>
                    <span className="text-[11px] text-[var(--argus-muted)]">
                      From project records
                    </span>
                  </div>

                  {plannedAssets.length === 0 ? (
                    <div className="rounded-xl border border-dashed border-[var(--argus-border)] bg-[var(--argus-subtle)]/40 p-4 text-center text-[var(--argus-muted)]">
                      No planned equipment assigned to this zone (receiving, staging, or support
                      area).
                    </div>
                  ) : (
                    <div className="space-y-1.5">
                      {plannedAssets.map((a) => (
                        <Link
                          key={a.asset_id}
                          to={`/equipment/${encodeURIComponent(a.asset_id)}`}
                          className="flex items-center justify-between rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)] px-3 py-2.5 hover:border-indigo-400 hover:bg-[var(--argus-subtle)]/50"
                        >
                          <span className="flex items-center gap-2.5 min-w-0">
                            <EquipmentCategoryIcon category={a.category} />
                            <span className="min-w-0">
                              <span className="block truncate font-mono font-semibold text-indigo-600 dark:text-indigo-400">
                                {a.tag_number}
                              </span>
                              <span className="block truncate text-[11px] text-[var(--argus-muted)]">
                                {a.category} · {a.model_number}
                              </span>
                            </span>
                          </span>
                          <ExternalLink className="h-3.5 w-3.5 shrink-0 text-[var(--argus-muted)]" />
                        </Link>
                      ))}
                    </div>
                  )}
                </div>

                {/* Historical Observations */}
                {historicalZoneObservations.length > 0 ? (
                  <div className="border-t border-[var(--argus-border)] pt-3">
                    <div className="font-semibold text-[var(--argus-text)]">
                      Historical Zone Observations ({historicalZoneObservations.length})
                    </div>
                    <p className="mt-0.5 text-[11px] text-[var(--argus-muted)]">
                      Recorded from past inspections — not live location tracking.
                    </p>
                  </div>
                ) : null}
              </div>
            </SurfaceCard>
          ) : null}
        </div>
      </div>

      {/* Authoritative Source Plan Preview Modal */}
      <SourcePlanModal
        open={sourceModalOpen}
        onClose={() => setSourceModalOpen(false)}
        floorplans={floorplans}
        selectedFloorplan={selectedSourcePlan}
        onSelectFloorplan={setSelectedSourcePlan}
        svgContent={sourceSvgContent}
      />
    </div>
  );
}
