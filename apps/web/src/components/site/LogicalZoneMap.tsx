import { useMemo } from "react";
import { motion, AnimatePresence } from "framer-motion";
import type { EquipmentAsset, InspectionResult, SiteLocation } from "../../types/argus";

export type ZoneCategory =
  | "discrepancy"
  | "receiving"
  | "storage"
  | "staging"
  | "electrical"
  | "mechanical";

export interface ZoneThemeStyle {
  category: ZoneCategory;
  label: string;
  lightFill: string;
  lightBorder: string;
  lightText: string;
  lightBadgeBg: string;
  darkFill: string;
  darkBorder: string;
  darkText: string;
  darkBadgeBg: string;
}

export const ZONE_STYLES: Record<ZoneCategory, ZoneThemeStyle> = {
  receiving: {
    category: "receiving",
    label: "Receiving",
    lightFill: "#DFF5EC",
    lightBorder: "#86EFAC",
    lightText: "#065F46",
    lightBadgeBg: "#FFFFFF",
    darkFill: "rgba(16, 185, 129, 0.14)",
    darkBorder: "rgba(52, 211, 153, 0.35)",
    darkText: "#6EE7B7",
    darkBadgeBg: "rgba(15, 23, 42, 0.65)",
  },
  storage: {
    category: "storage",
    label: "Storage",
    lightFill: "#EDE9FE",
    lightBorder: "#C4B5FD",
    lightText: "#4C1D95",
    lightBadgeBg: "#FFFFFF",
    darkFill: "rgba(139, 92, 246, 0.16)",
    darkBorder: "rgba(167, 139, 250, 0.35)",
    darkText: "#DDD6FE",
    darkBadgeBg: "rgba(15, 23, 42, 0.65)",
  },
  staging: {
    category: "staging",
    label: "Material Staging",
    lightFill: "#FFF2D6",
    lightBorder: "#FCD34D",
    lightText: "#92400E",
    lightBadgeBg: "#FFFFFF",
    darkFill: "rgba(245, 158, 11, 0.16)",
    darkBorder: "rgba(251, 191, 36, 0.35)",
    darkText: "#FDE68A",
    darkBadgeBg: "rgba(15, 23, 42, 0.65)",
  },
  electrical: {
    category: "electrical",
    label: "Electrical",
    lightFill: "#DFECFF",
    lightBorder: "#93C5FD",
    lightText: "#1E40AF",
    lightBadgeBg: "#FFFFFF",
    darkFill: "rgba(59, 130, 246, 0.16)",
    darkBorder: "rgba(96, 165, 250, 0.35)",
    darkText: "#BFDBFE",
    darkBadgeBg: "rgba(15, 23, 42, 0.65)",
  },
  mechanical: {
    category: "mechanical",
    label: "Mechanical / Data Hall",
    lightFill: "#DCEFF4",
    lightBorder: "#7DD3FC",
    lightText: "#155E75",
    lightBadgeBg: "#FFFFFF",
    darkFill: "rgba(14, 165, 233, 0.15)",
    darkBorder: "rgba(56, 189, 248, 0.35)",
    darkText: "#BAE6FD",
    darkBadgeBg: "rgba(15, 23, 42, 0.65)",
  },
  discrepancy: {
    category: "discrepancy",
    label: "Confirmed Discrepancy",
    lightFill: "#FDE7EC",
    lightBorder: "#FDA4AF",
    lightText: "#9F1239",
    lightBadgeBg: "#FFFFFF",
    darkFill: "rgba(225, 29, 72, 0.18)",
    darkBorder: "rgba(251, 113, 133, 0.45)",
    darkText: "#FECDD3",
    darkBadgeBg: "rgba(15, 23, 42, 0.7)",
  },
};

export function classifyZoneCategory(
  loc: SiteLocation,
  hasDiscrepancy: boolean,
): ZoneCategory {
  if (hasDiscrepancy) return "discrepancy";
  const text = `${loc.location_type} ${loc.room} ${loc.zone ?? ""} ${loc.location_id}`.toLowerCase();
  if (text.includes("receiv") || text.includes("dock")) return "receiving";
  if (text.includes("stor") || text.includes("warehouse")) return "storage";
  if (text.includes("stag") || text.includes("rigging")) return "staging";
  if (
    text.includes("elec") ||
    text.includes("ups") ||
    text.includes("swgr") ||
    text.includes("switchgear") ||
    text.includes("dist") ||
    text.includes("power")
  ) {
    return "electrical";
  }
  return "mechanical";
}

function ZoneGlyph({ category, color }: { category: ZoneCategory; color: string }) {
  switch (category) {
    case "receiving":
      return (
        <path
          d="M4 7l8-4 8 4v10l-8 4-8-4V7zm8 4l8-4m-8 4v10m0-10L4 7"
          stroke={color}
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
          fill="none"
        />
      );
    case "storage":
      return (
        <path
          d="M4 6h16v4H4V6zm2 4v9h12v-9M10 14h4"
          stroke={color}
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
          fill="none"
        />
      );
    case "staging":
      return (
        <path
          d="M12 3l9 4.5-9 4.5-9-4.5L12 3zm-9 9l9 4.5 9-4.5M3 16.5L12 21l9-4.5"
          stroke={color}
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
          fill="none"
        />
      );
    case "electrical":
      return (
        <path
          d="M13 3L5 14h6l-1 7 9-11h-6l0-7z"
          stroke={color}
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
          fill="none"
        />
      );
    case "discrepancy":
      return (
        <path
          d="M12 4L3 20h18L12 4zm0 6v4m0 3.5h.01"
          stroke={color}
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
          fill="none"
        />
      );
    default:
      return (
        <path
          d="M12 8a4 4 0 100 8 4 4 0 000-8zm0-5v2m0 14v2m9-9h-2M5 12H3m15.36-6.36l-1.41 1.41M7.05 16.95l-1.41 1.41m12.72 0l-1.41-1.41M7.05 7.05L5.64 5.64"
          stroke={color}
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
          fill="none"
        />
      );
  }
}

export function LogicalZoneMap({
  floorLabel,
  locations,
  assets,
  inspections,
  selectedZoneId,
  onSelectZone,
  zoom,
  isDark,
}: {
  floorLabel: string;
  locations: SiteLocation[];
  assets: EquipmentAsset[];
  inspections: InspectionResult[];
  selectedZoneId: string;
  onSelectZone: (locationId: string) => void;
  zoom: number;
  isDark: boolean;
}) {
  const discrepanciesByZone = useMemo(() => {
    const map = new Map<string, InspectionResult[]>();
    for (const insp of inspections) {
      const sv = insp.spatial_verification;
      if (!sv || sv.status !== "MISMATCH") continue;
      if (sv.observed_location_id) {
        const list = map.get(sv.observed_location_id) ?? [];
        list.push(insp);
        map.set(sv.observed_location_id, list);
      }
      if (sv.planned_location_id && sv.planned_location_id !== sv.observed_location_id) {
        const list = map.get(sv.planned_location_id) ?? [];
        list.push(insp);
        map.set(sv.planned_location_id, list);
      }
    }
    return map;
  }, [inspections]);

  const cols = Math.min(Math.max(locations.length, 1), 3);
  const rows = Math.max(Math.ceil(locations.length / cols), 1);
  const cardWidth = cols === 2 ? 420 : 284;
  const cardHeight = 320;
  const gap = 22;
  const padX = 28;
  const headerH = 74;
  const svgWidth = padX * 2 + cols * cardWidth + (cols - 1) * gap;
  const svgHeight = headerH + rows * cardHeight + (rows - 1) * gap + 28;

  const canvasBg = isDark ? "#111827" : "#FAFBFD";
  const gridStroke = isDark ? "#1F2937" : "#E5E7EB";
  const headingInk = isDark ? "#F3F4F6" : "#111827";
  const mutedInk = isDark ? "#9CA3AF" : "#6B7280";
  const pillBg = isDark ? "#1F2937" : "#EEF2FF";
  const pillInk = isDark ? "#A5B4FC" : "#4338CA";

  return (
    <div className="overflow-auto rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/40 p-2 sm:p-3">
      <AnimatePresence mode="wait">
        <motion.div
          key={floorLabel}
          initial={{ opacity: 0, y: 4 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -4 }}
          transition={{ duration: 0.18, ease: [0.23, 1, 0.32, 1] }}
          style={{
            transform: `scale(${zoom})`,
            transformOrigin: "top left",
            width: zoom > 1 ? `${zoom * 100}%` : "100%",
          }}
        >
          <svg
            viewBox={`0 0 ${svgWidth} ${svgHeight}`}
            role="region"
            aria-label={`Interactive logical zone map for ${floorLabel}`}
            className="h-auto w-full min-w-[300px] select-none rounded-xl shadow-xs"
            style={{ backgroundColor: canvasBg }}
          >
            <defs>
              <pattern
                id="argus-blueprint-grid"
                width="24"
                height="24"
                patternUnits="userSpaceOnUse"
              >
                <path
                  d="M 24 0 L 0 0 0 24"
                  fill="none"
                  stroke={gridStroke}
                  strokeWidth="0.75"
                />
              </pattern>
            </defs>

            {/* Subtle Blueprint Grid Canvas */}
            <rect width={svgWidth} height={svgHeight} rx="12" fill={canvasBg} />
            <rect width={svgWidth} height={svgHeight} rx="12" fill="url(#argus-blueprint-grid)" />

            {/* Map Header */}
            <text
              x={padX}
              y={32}
              fill={headingInk}
              fontFamily="Plus Jakarta Sans, Inter, sans-serif"
              fontSize="16"
              fontWeight="700"
            >
              {floorLabel}
            </text>
            <text
              x={padX}
              y={52}
              fill={mutedInk}
              fontFamily="Inter, sans-serif"
              fontSize="11.5"
            >
              {locations[0]?.building ? `${locations[0].building} · ` : ""}
              Synthetic logical zone map — not to scale
            </text>

            {/* Floor Zone Count Pill */}
            <g transform={`translate(${svgWidth - padX - 122}, 20)`}>
              <rect width="122" height="26" rx="13" fill={pillBg} />
              <text
                x="61"
                y="17"
                textAnchor="middle"
                fill={pillInk}
                fontFamily="Inter, sans-serif"
                fontSize="11"
                fontWeight="600"
              >
                {locations.length} Logical Zone{locations.length === 1 ? "" : "s"}
              </text>
            </g>

            {/* Logical Zone Cards */}
            {locations.map((loc, idx) => {
              const col = idx % cols;
              const row = Math.floor(idx / cols);
              const x = padX + col * (cardWidth + gap);
              const y = headerH + row * (cardHeight + gap);

              const zoneAssets = assets.filter((a) => a.planned_location_id === loc.location_id);
              const mismatches = discrepanciesByZone.get(loc.location_id) ?? [];
              const hasDiscrepancy = mismatches.length > 0;
              const category = classifyZoneCategory(loc, hasDiscrepancy);
              const style = ZONE_STYLES[category];
              const isSelected = selectedZoneId === loc.location_id;

              const fill = isDark ? style.darkFill : style.lightFill;
              const border = isSelected
                ? isDark
                  ? "#818CF8"
                  : "#4F46E5"
                : isDark
                  ? style.darkBorder
                  : style.lightBorder;
              const textColor = isDark ? style.darkText : style.lightText;
              const badgeBg = isDark ? style.darkBadgeBg : style.lightBadgeBg;
              const itemBg = isDark ? "rgba(15, 23, 42, 0.55)" : "rgba(255, 255, 255, 0.85)";
              const itemBorder = isDark ? "rgba(148, 163, 184, 0.2)" : "rgba(17, 24, 39, 0.08)";

              const visibleAssets = zoneAssets.slice(0, 4);
              const overflowCount = Math.max(zoneAssets.length - visibleAssets.length, 0);

              return (
                <g
                  key={loc.location_id}
                  role="button"
                  tabIndex={0}
                  aria-pressed={isSelected}
                  aria-label={`${loc.room} (${loc.location_id}), ${zoneAssets.length} planned equipment${hasDiscrepancy ? ", discrepancy recorded" : ""}`}
                  onClick={() => onSelectZone(loc.location_id)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") {
                      e.preventDefault();
                      onSelectZone(loc.location_id);
                    }
                  }}
                  style={{ cursor: "pointer", outline: "none" }}
                >
                  {/* Selection Halo */}
                  {isSelected ? (
                    <rect
                      x={x - 4}
                      y={y - 4}
                      width={cardWidth + 8}
                      height={cardHeight + 8}
                      rx="18"
                      fill="none"
                      stroke={isDark ? "#818CF8" : "#4F46E5"}
                      strokeOpacity="0.28"
                      strokeWidth="4"
                    />
                  ) : null}

                  {/* Zone Container */}
                  <rect
                    x={x}
                    y={y}
                    width={cardWidth}
                    height={cardHeight}
                    rx="14"
                    fill={fill}
                    stroke={border}
                    strokeWidth={isSelected ? "2.5" : "1.5"}
                  />

                  {/* Category Icon Badge */}
                  <rect x={x + 16} y={y + 16} width="34" height="34" rx="10" fill={badgeBg} />
                  <g transform={`translate(${x + 21}, ${y + 21})`}>
                    <ZoneGlyph category={category} color={textColor} />
                  </g>

                  {/* Equipment Count Pill */}
                  <g transform={`translate(${x + cardWidth - 108}, ${y + 20})`}>
                    <rect width="92" height="24" rx="12" fill={badgeBg} />
                    <text
                      x="46"
                      y="15.5"
                      textAnchor="middle"
                      fill={textColor}
                      fontFamily="Inter, sans-serif"
                      fontSize="10.5"
                      fontWeight="600"
                    >
                      {zoneAssets.length} planned
                    </text>
                  </g>

                  {/* Room Name & Zone Label */}
                  <text
                    x={x + 16}
                    y={y + 74}
                    fill={headingInk}
                    fontFamily="Plus Jakarta Sans, Inter, sans-serif"
                    fontSize="14.5"
                    fontWeight="700"
                  >
                    {loc.room.length > 28 ? `${loc.room.slice(0, 27)}…` : loc.room}
                  </text>
                  <text
                    x={x + 16}
                    y={y + 92}
                    fill={mutedInk}
                    fontFamily="Inter, sans-serif"
                    fontSize="11.5"
                  >
                    {loc.zone ?? loc.location_type}
                  </text>

                  {/* Location ID & QR Marker Badges */}
                  <rect
                    x={x + 16}
                    y={y + 104}
                    width={cardWidth - 32}
                    height="26"
                    rx="8"
                    fill={badgeBg}
                  />
                  <text
                    x={x + 25}
                    y={y + 121}
                    fill={textColor}
                    fontFamily="JetBrains Mono, monospace"
                    fontSize="10.5"
                    fontWeight="600"
                  >
                    {loc.location_id}
                  </text>
                  <text
                    x={x + cardWidth - 25}
                    y={y + 121}
                    textAnchor="end"
                    fill={mutedInk}
                    fontFamily="JetBrains Mono, monospace"
                    fontSize="10"
                  >
                    {loc.marker_code ?? "No QR"}
                  </text>

                  {/* Discrepancy Indicator if Supported */}
                  {hasDiscrepancy ? (
                    <g transform={`translate(${x + 16}, ${y + 138})`}>
                      <rect
                        width={cardWidth - 32}
                        height="24"
                        rx="7"
                        fill={isDark ? "rgba(225, 29, 72, 0.3)" : "#FFE4E6"}
                        stroke={isDark ? "#FB7185" : "#F43F5E"}
                        strokeWidth="1"
                      />
                      <text
                        x="10"
                        y="15.5"
                        fill={isDark ? "#FECDD3" : "#9F1239"}
                        fontFamily="Inter, sans-serif"
                        fontSize="10.5"
                        fontWeight="600"
                      >
                        Location mismatch ({mismatches.length} inspection
                        {mismatches.length === 1 ? "" : "s"})
                      </text>
                    </g>
                  ) : null}

                  {/* Planned Equipment Logical List */}
                  {visibleAssets.length === 0 ? (
                    <g transform={`translate(${x + 16}, ${y + (hasDiscrepancy ? 172 : 146)})`}>
                      <rect
                        width={cardWidth - 32}
                        height="38"
                        rx="9"
                        fill={itemBg}
                        stroke={itemBorder}
                        strokeDasharray="4 3"
                      />
                      <text
                        x={(cardWidth - 32) / 2}
                        y="23"
                        textAnchor="middle"
                        fill={mutedInk}
                        fontFamily="Inter, sans-serif"
                        fontSize="11"
                      >
                        No planned equipment in this zone
                      </text>
                    </g>
                  ) : (
                    visibleAssets.map((asset, aIdx) => {
                      const ay = y + (hasDiscrepancy ? 170 : 144) + aIdx * 34;
                      return (
                        <g key={asset.asset_id} transform={`translate(${x + 16}, ${ay})`}>
                          <rect
                            width={cardWidth - 32}
                            height="28"
                            rx="8"
                            fill={itemBg}
                            stroke={itemBorder}
                          />
                          <text
                            x="10"
                            y="18"
                            fill={headingInk}
                            fontFamily="JetBrains Mono, monospace"
                            fontSize="10.5"
                            fontWeight="600"
                          >
                            {asset.tag_number}
                          </text>
                          <text
                            x={cardWidth - 42}
                            y="18"
                            textAnchor="end"
                            fill={mutedInk}
                            fontFamily="Inter, sans-serif"
                            fontSize="10.5"
                          >
                            {asset.category}
                          </text>
                        </g>
                      );
                    })
                  )}

                  {overflowCount > 0 ? (
                    <text
                      x={x + 18}
                      y={y + cardHeight - 14}
                      fill={textColor}
                      fontFamily="Inter, sans-serif"
                      fontSize="10.5"
                      fontWeight="600"
                    >
                      +{overflowCount} more planned asset{overflowCount === 1 ? "" : "s"}
                    </text>
                  ) : null}
                </g>
              );
            })}
          </svg>
        </motion.div>
      </AnimatePresence>
    </div>
  );
}
