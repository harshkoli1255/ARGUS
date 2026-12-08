import { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  Camera,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  FileImage,
  Maximize2,
  RotateCcw,
  Upload,
  X,
} from "lucide-react";

const ALLOWED_MIME_TYPES = new Set(["image/jpeg", "image/png", "image/webp"]);
const ALLOWED_EXTENSIONS = new Set([".jpg", ".jpeg", ".png", ".webp"]);
const HEIC_MIME_TYPES = new Set(["image/heic", "image/heif"]);
const HEIC_EXTENSIONS = new Set([".heic", ".heif"]);

export const DEFAULT_MAX_FILES = 6;
export const DEFAULT_MAX_SIZE_BYTES = 10 * 1024 * 1024;

export interface MergeEvidenceResult {
  nextFiles: File[];
  addedCount: number;
  errors: string[];
}

function hasAllowedExtension(filename: string): boolean {
  const dotIdx = filename.lastIndexOf(".");
  if (dotIdx === -1) return false;
  return ALLOWED_EXTENSIONS.has(filename.slice(dotIdx).toLowerCase());
}

function isHeicFile(file: File): boolean {
  if (file.type && HEIC_MIME_TYPES.has(file.type.toLowerCase())) {
    return true;
  }
  const dotIdx = file.name.lastIndexOf(".");
  return dotIdx !== -1 && HEIC_EXTENSIONS.has(file.name.slice(dotIdx).toLowerCase());
}

export function isSupportedImageFile(file: File): boolean {
  if (file.type) {
    return ALLOWED_MIME_TYPES.has(file.type.toLowerCase());
  }
  return hasAllowedExtension(file.name);
}

export function formatEvidenceSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

/**
 * Validate incoming equipment photos and merge them into the current attachment list.
 * Retains valid files even when a drop contains a mix of valid and invalid files.
 */
export function validateAndMergeEvidenceFiles(
  existing: File[],
  incoming: File[],
  options?: { maxFiles?: number; maxSizeBytes?: number },
): MergeEvidenceResult {
  const maxFiles = options?.maxFiles ?? DEFAULT_MAX_FILES;
  const maxSizeBytes = options?.maxSizeBytes ?? DEFAULT_MAX_SIZE_BYTES;
  const errors: string[] = [];
  const accepted: File[] = [];
  const seenKeys = new Set(existing.map((f) => `${f.name}:${f.size}`));

  let skippedForLimit = 0;

  for (const file of incoming) {
    if (isHeicFile(file)) {
      errors.push(
        `"${file.name}" is HEIC/HEIF. On iPhone: Settings -> Camera -> Formats -> Most Compatible (JPEG), or export as JPEG/PNG.`,
      );
      continue;
    }
    if (!isSupportedImageFile(file)) {
      errors.push(`"${file.name}" is not supported. Use JPEG, PNG, or WebP images.`);
      continue;
    }
    if (file.size === 0) {
      errors.push(`"${file.name}" is empty (0 bytes).`);
      continue;
    }
    if (file.size > maxSizeBytes) {
      errors.push(`"${file.name}" exceeds the ${Math.round(maxSizeBytes / (1024 * 1024))} MB limit.`);
      continue;
    }
    const key = `${file.name}:${file.size}`;
    if (seenKeys.has(key)) {
      errors.push(`"${file.name}" is already attached.`);
      continue;
    }
    if (existing.length + accepted.length >= maxFiles) {
      skippedForLimit += 1;
      continue;
    }
    seenKeys.add(key);
    accepted.push(file);
  }

  if (skippedForLimit > 0) {
    errors.push(`Maximum of ${maxFiles} images allowed; ${skippedForLimit} extra file(s) skipped.`);
  }

  return {
    nextFiles: [...existing, ...accepted],
    addedCount: accepted.length,
    errors,
  };
}

interface EvidenceDropzoneProps {
  files: File[];
  previews: string[];
  onAddFiles: (incoming: File[]) => void;
  onReplaceFile?: (index: number, file: File) => void;
  onRemoveFile: (index: number) => void;
  onClearFiles: () => void;
  disabled?: boolean;
  maxFiles?: number;
}

/**
 * Accessible drag-and-drop evidence upload dropzone with camera capture and file previews.
 */
export function EvidenceDropzone({
  files,
  previews,
  onAddFiles,
  onReplaceFile,
  onRemoveFile,
  onClearFiles,
  disabled = false,
  maxFiles = DEFAULT_MAX_FILES,
}: EvidenceDropzoneProps) {
  const [isDragging, setIsDragging] = useState(false);
  const [previewIndex, setPreviewIndex] = useState<number | null>(null);
  const dragDepthRef = useRef(0);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    if (previewIndex === null) return;
    if (previewIndex >= files.length) {
      setPreviewIndex(null);
      return;
    }
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setPreviewIndex(null);
      } else if (e.key === "ArrowRight" && files.length > 1) {
        setPreviewIndex((prev) => (prev === null ? null : (prev + 1) % files.length));
      } else if (e.key === "ArrowLeft" && files.length > 1) {
        setPreviewIndex((prev) =>
          prev === null ? null : (prev - 1 + files.length) % files.length,
        );
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [previewIndex, files.length]);

  useEffect(() => {
    const preventWindowDrop = (event: DragEvent) => {
      event.preventDefault();
    };
    window.addEventListener("dragover", preventWindowDrop);
    window.addEventListener("drop", preventWindowDrop);
    return () => {
      window.removeEventListener("dragover", preventWindowDrop);
      window.removeEventListener("drop", preventWindowDrop);
    };
  }, []);

  const openFilePicker = () => {
    if (disabled) return;
    fileInputRef.current?.click();
  };

  const handleDragEnter = (event: React.DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    event.stopPropagation();
    if (disabled) return;
    dragDepthRef.current += 1;
    setIsDragging(true);
  };

  const handleDragOver = (event: React.DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    event.stopPropagation();
    if (disabled) return;
    event.dataTransfer.dropEffect = "copy";
    if (!isDragging) setIsDragging(true);
  };

  const handleDragLeave = (event: React.DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    event.stopPropagation();
    dragDepthRef.current = Math.max(0, dragDepthRef.current - 1);
    if (dragDepthRef.current === 0) {
      setIsDragging(false);
    }
  };

  const handleDrop = (event: React.DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    event.stopPropagation();
    dragDepthRef.current = 0;
    setIsDragging(false);
    if (disabled) return;
    const dropped = Array.from(event.dataTransfer.files ?? []);
    if (dropped.length > 0) {
      onAddFiles(dropped);
    }
  };

  const handleKeyDown = (event: React.KeyboardEvent<HTMLDivElement>) => {
    if (disabled) return;
    if (event.target !== event.currentTarget) return;
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      openFilePicker();
    }
  };

  return (
    <div className="space-y-3">
      <div
        role="region"
        aria-label="Equipment evidence upload dropzone"
        aria-disabled={disabled}
        data-testid="evidence-dropzone"
        data-drag-active={isDragging ? "true" : "false"}
        tabIndex={disabled ? -1 : 0}
        onClick={openFilePicker}
        onKeyDown={handleKeyDown}
        onDragEnter={handleDragEnter}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        className={[
          "group relative cursor-pointer rounded-2xl border-2 border-dashed p-5 text-center transition-[border-color,background-color,box-shadow] duration-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 motion-reduce:transition-none",
          disabled ? "cursor-not-allowed opacity-60" : "",
          isDragging
            ? "border-indigo-500 bg-indigo-50/85 ring-4 ring-indigo-500/15 dark:border-indigo-400 dark:bg-indigo-950/50 dark:ring-indigo-400/20"
            : "border-[var(--argus-border)] bg-[var(--argus-subtle)]/55 hover:border-indigo-400/70 hover:bg-indigo-50/35 dark:hover:border-indigo-500/60 dark:hover:bg-indigo-950/20",
        ].join(" ")}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept="image/jpeg,image/png,image/webp"
          multiple
          disabled={disabled}
          className="hidden"
          onChange={(e) => {
            if (e.target.files && e.target.files.length > 0) {
              onAddFiles(Array.from(e.target.files));
            }
            e.currentTarget.value = "";
          }}
        />

        <div className="flex flex-col items-center gap-2.5">
          <div
            className={[
              "flex h-11 w-11 items-center justify-center rounded-xl border transition-transform duration-200 motion-reduce:transition-none",
              isDragging
                ? "-translate-y-0.5 scale-105 border-indigo-300 bg-indigo-100 text-indigo-700 dark:border-indigo-600 dark:bg-indigo-900/70 dark:text-indigo-200"
                : "border-[var(--argus-border)] bg-[var(--argus-surface)] text-indigo-600 group-hover:-translate-y-0.5 dark:text-indigo-400",
            ].join(" ")}
          >
            <Upload className="h-5 w-5" aria-hidden="true" />
          </div>

          <div className="space-y-0.5">
            <p className="text-sm font-semibold text-[var(--argus-text)]">
              {isDragging ? "Drop your photos here" : "Drag and drop equipment photos"}
            </p>
            <p className="text-xs text-[var(--argus-muted)]">
              or browse files from your device
            </p>
          </div>

          <div
            className="flex flex-wrap items-center justify-center gap-2 pt-1"
            onClick={(e) => e.stopPropagation()}
          >
            <label className="argus-press inline-flex min-h-[44px] cursor-pointer items-center gap-1.5 rounded-xl border border-indigo-200 bg-indigo-50 px-4 py-2 text-xs font-semibold text-indigo-700 hover:bg-indigo-100 dark:border-indigo-700/80 dark:bg-indigo-950/60 dark:text-indigo-200 dark:hover:bg-indigo-900/60">
              <Camera className="h-4 w-4" aria-hidden="true" />
              Take Photo
              <input
                type="file"
                accept="image/*"
                capture="environment"
                disabled={disabled}
                className="hidden"
                onChange={(e) => {
                  if (e.target.files && e.target.files.length > 0) {
                    onAddFiles(Array.from(e.target.files));
                  }
                  e.currentTarget.value = "";
                }}
              />
            </label>

            <button
              type="button"
              disabled={disabled}
              onClick={openFilePicker}
              className="argus-press inline-flex min-h-[44px] items-center gap-1.5 rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)] px-4 py-2 text-xs font-medium text-[var(--argus-text)] hover:bg-[var(--argus-subtle)] disabled:opacity-50"
            >
              <FileImage className="h-4 w-4 text-indigo-600 dark:text-indigo-400" aria-hidden="true" />
              Upload Photos
            </button>
          </div>

          <p className="text-[11px] text-[var(--argus-muted)]">
            JPEG, PNG, WebP · Max 10 MB per image · Up to {maxFiles} images
            {files.length > 0 ? ` · ${files.length}/${maxFiles} attached` : ""}
          </p>
        </div>
      </div>

      {files.length > 0 ? (
        <div className="space-y-2" data-testid="attached-evidence-list">
          <div className="flex items-center justify-between text-xs font-medium">
            <span className="text-[var(--argus-text)]">
              Attached Evidence ({files.length}/{maxFiles})
            </span>
            <button
              type="button"
              onClick={onClearFiles}
              className="text-rose-600 hover:underline dark:text-rose-400"
            >
              Clear all
            </button>
          </div>

          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            {files.map((file, idx) => (
              <div
                key={`${file.name}-${file.size}-${idx}`}
                className="flex items-center gap-2.5 rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/70 p-2"
              >
                {previews[idx] ? (
                  <button
                    type="button"
                    onClick={() => setPreviewIndex(idx)}
                    aria-label={`Preview ${file.name}`}
                    title="Click to preview image"
                    className="group/thumb relative h-12 w-12 shrink-0 overflow-hidden rounded-lg border border-[var(--argus-border)] focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500"
                  >
                    <img
                      src={previews[idx]}
                      alt={file.name}
                      className="h-full w-full object-cover transition-transform duration-150 group-hover/thumb:scale-105"
                    />
                    <span className="absolute inset-0 flex items-center justify-center bg-slate-950/35 opacity-0 transition-opacity group-hover/thumb:opacity-100">
                      <Maximize2 className="h-3.5 w-3.5 text-white" aria-hidden="true" />
                    </span>
                  </button>
                ) : (
                  <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-lg border border-[var(--argus-border)] bg-[var(--argus-surface)] text-[var(--argus-muted)]">
                    <FileImage className="h-5 w-5" aria-hidden="true" />
                  </div>
                )}

                <div className="min-w-0 flex-1">
                  <button
                    type="button"
                    onClick={() => previews[idx] && setPreviewIndex(idx)}
                    className="block max-w-full truncate text-left text-xs font-medium text-[var(--argus-text)] hover:text-indigo-600 dark:hover:text-indigo-400"
                    title={file.name}
                  >
                    {file.name}
                  </button>
                  <div className="mt-0.5 flex flex-wrap items-center gap-1.5 text-[11px] text-[var(--argus-muted)]">
                    <span>{formatEvidenceSize(file.size)}</span>
                    <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-1.5 py-0.5 text-[10px] font-semibold text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300">
                      <CheckCircle2 className="h-2.5 w-2.5" aria-hidden="true" />
                      Ready
                    </span>
                  </div>
                </div>

                <div className="flex shrink-0 items-center gap-1">
                  {onReplaceFile ? (
                    <label
                      title={`Retake ${file.name}`}
                      aria-label={`Retake ${file.name}`}
                      className="inline-flex h-8 w-8 cursor-pointer items-center justify-center rounded-lg text-[var(--argus-muted)] transition-colors hover:bg-indigo-50 hover:text-indigo-600 dark:hover:bg-indigo-950/50 dark:hover:text-indigo-300"
                    >
                      <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
                      <input
                        type="file"
                        accept="image/*"
                        capture="environment"
                        disabled={disabled}
                        className="hidden"
                        onChange={(e) => {
                          if (e.target.files && e.target.files[0]) {
                            onReplaceFile(idx, e.target.files[0]);
                          }
                          e.currentTarget.value = "";
                        }}
                      />
                    </label>
                  ) : null}
                  <button
                    type="button"
                    disabled={disabled}
                    onClick={() => onRemoveFile(idx)}
                    aria-label={`Remove ${file.name}`}
                    className="inline-flex h-8 w-8 items-center justify-center rounded-lg text-[var(--argus-muted)] transition-colors hover:bg-rose-50 hover:text-rose-600 disabled:opacity-50 dark:hover:bg-rose-950/50 dark:hover:text-rose-300"
                  >
                    <X className="h-4 w-4" aria-hidden="true" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      ) : null}

      <AnimatePresence>
        {previewIndex !== null && files[previewIndex] && previews[previewIndex] ? (
          <motion.div
            role="dialog"
            aria-modal="true"
            aria-label={`Image preview: ${files[previewIndex].name}`}
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.16 }}
            onClick={() => setPreviewIndex(null)}
            className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/75 p-4 backdrop-blur-sm"
          >
            <motion.div
              initial={{ opacity: 0, scale: 0.96 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.96 }}
              transition={{ duration: 0.18, ease: [0.23, 1, 0.32, 1] }}
              onClick={(e) => e.stopPropagation()}
              className="relative flex max-h-[90vh] w-full max-w-3xl flex-col overflow-hidden rounded-2xl border border-[var(--argus-border)] bg-[var(--argus-surface)] shadow-2xl"
            >
              <div className="flex items-center justify-between gap-3 border-b border-[var(--argus-border)] px-4 py-3">
                <div className="min-w-0">
                  <p className="truncate text-sm font-semibold text-[var(--argus-text)]">
                    {files[previewIndex].name}
                  </p>
                  <p className="text-xs text-[var(--argus-muted)]">
                    {formatEvidenceSize(files[previewIndex].size)} · Image {previewIndex + 1} of{" "}
                    {files.length}
                  </p>
                </div>
                <button
                  type="button"
                  aria-label="Close image preview"
                  onClick={() => setPreviewIndex(null)}
                  className="inline-flex h-8 w-8 items-center justify-center rounded-lg text-[var(--argus-muted)] hover:bg-[var(--argus-subtle)] hover:text-[var(--argus-text)]"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>

              <div className="relative flex min-h-[260px] flex-1 items-center justify-center bg-slate-950/90 p-4">
                <img
                  src={previews[previewIndex]}
                  alt={files[previewIndex].name}
                  className="max-h-[70vh] max-w-full rounded-lg object-contain"
                />

                {files.length > 1 ? (
                  <>
                    <button
                      type="button"
                      aria-label="Previous image"
                      onClick={() =>
                        setPreviewIndex((prev) =>
                          prev === null ? 0 : (prev - 1 + files.length) % files.length,
                        )
                      }
                      className="absolute left-3 top-1/2 flex h-9 w-9 -translate-y-1/2 items-center justify-center rounded-full bg-slate-900/80 text-white shadow-md hover:bg-slate-900"
                    >
                      <ChevronLeft className="h-5 w-5" />
                    </button>
                    <button
                      type="button"
                      aria-label="Next image"
                      onClick={() =>
                        setPreviewIndex((prev) =>
                          prev === null ? 0 : (prev + 1) % files.length,
                        )
                      }
                      className="absolute right-3 top-1/2 flex h-9 w-9 -translate-y-1/2 items-center justify-center rounded-full bg-slate-900/80 text-white shadow-md hover:bg-slate-900"
                    >
                      <ChevronRight className="h-5 w-5" />
                    </button>
                  </>
                ) : null}
              </div>
            </motion.div>
          </motion.div>
        ) : null}
      </AnimatePresence>
    </div>
  );
}
