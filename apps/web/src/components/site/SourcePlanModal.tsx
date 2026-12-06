import { FileText, X } from "lucide-react";
import { SelectField } from "../ui/Primitives";

export function SourcePlanModal({
  open,
  onClose,
  floorplans,
  selectedFloorplan,
  onSelectFloorplan,
  svgContent,
}: {
  open: boolean;
  onClose: () => void;
  floorplans: string[];
  selectedFloorplan: string;
  onSelectFloorplan: (filename: string) => void;
  svgContent: string;
}) {
  if (!open) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Original Source Floor Plan"
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
    >
      <div
        className="fixed inset-0 bg-slate-900/55 backdrop-blur-xs"
        onClick={onClose}
      />
      <div className="argus-card relative z-10 flex max-h-[90vh] w-full max-w-4xl flex-col overflow-hidden rounded-2xl shadow-2xl">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--argus-border)] px-5 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600 dark:bg-indigo-950/50 dark:text-indigo-300">
              <FileText className="h-4 w-4" />
            </div>
            <div>
              <h3 className="font-display text-sm font-bold text-[var(--argus-text)]">
                Authoritative Source Document (Preserved)
              </h3>
              <p className="text-xs text-[var(--argus-muted)]">
                Unmodified evidence-registry SVG artifact — distinct from the interactive Concept C
                zone view
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {floorplans.length > 0 ? (
              <SelectField
                aria-label="Select Source Floor Plan"
                value={selectedFloorplan}
                onChange={(e) => onSelectFloorplan(e.target.value)}
                className="font-mono"
              >
                {floorplans.map((fp) => (
                  <option key={fp} value={fp}>
                    {fp}
                  </option>
                ))}
              </SelectField>
            ) : null}
            <button
              type="button"
              aria-label="Close source plan preview"
              onClick={onClose}
              className="flex h-9 w-9 items-center justify-center rounded-xl border border-[var(--argus-border)] text-[var(--argus-muted)] hover:bg-[var(--argus-subtle)] hover:text-[var(--argus-text)]"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        <div className="overflow-auto bg-slate-950 p-4">
          {svgContent ? (
            <img
              src={`data:image/svg+xml;charset=utf-8,${encodeURIComponent(svgContent)}`}
              alt={`Original source floor plan ${selectedFloorplan}`}
              className="mx-auto max-w-full rounded-lg"
            />
          ) : (
            <p className="py-12 text-center text-xs text-slate-400">
              Loading original SVG source document...
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
