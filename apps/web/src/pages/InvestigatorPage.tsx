import { useEffect, useRef, useState } from "react";
import { useParams } from "react-router-dom";
import { motion } from "framer-motion";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Copy,
  Download,
  FlaskConical,
  Loader2,
  Play,
  RotateCcw,
  SlidersHorizontal,
  Sparkles,
} from "lucide-react";
import { argusApi } from "../api/client";
import {
  EvidenceDropzone,
  validateAndMergeEvidenceFiles,
} from "../components/investigator/EvidenceDropzone";
import { useArgus } from "../context/ArgusContext";
import { useToast } from "../components/ui/Toast";
import type {
  AgentRunRecord,
  CounterfactualResult,
  InspectionResult,
  PerceptionResult,
} from "../types/argus";
import {
  NonClearanceBanner,
  SelectField,
  StatusBadge,
  StepProgress,
  SurfaceCard,
} from "../components/ui/Primitives";
import { humanizeFindingTitle, humanizeStatus } from "../utils/labels";

const STEPS = [
  { id: "scope", title: "Scope", subtitle: "Intent & hints" },
  { id: "evidence", title: "Evidence", subtitle: "Photos or fixture" },
  { id: "verify", title: "Verify", subtitle: "Agent checks" },
  { id: "results", title: "Results", subtitle: "Findings & actions" },
];

const PIPELINE_STAGES = [
  "Stripping EXIF & checking image quality",
  "Extracting OCR text & QR zone markers",
  "Resolving project submittals & schedules",
  "Running Gemini grounded verification",
];

function formatFixtureChipLabel(filename: string): string {
  return filename
    .replace(/\.[a-z0-9]+$/i, "")
    .replace(/^fixture[_-]?/i, "")
    .replace(/[_-]+/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

export function InvestigatorPage() {
  const { id: routeInspectionId } = useParams<{ id?: string }>();
  const { selectedProjectId, inspections, refreshProjectData } = useArgus();
  const { notify } = useToast();
  const [pipelineStage, setPipelineStage] = useState(0);
  const [fixtures, setFixtures] = useState<string[]>([]);
  const [selectedFixture, setSelectedFixture] = useState("");
  const [intent, setIntent] = useState("INSTALLATION_CHECK");
  const [objective, setObjective] = useState(
    "Verify installed equipment against project records",
  );
  const [locationMarker, setLocationMarker] = useState("");
  const [assetTagHint, setAssetTagHint] = useState("");
  const [files, setFiles] = useState<File[]>([]);
  const [previews, setPreviews] = useState<string[]>([]);
  const [running, setRunning] = useState(false);
  const submittingRef = useRef(false);
  const [lastResumeRunId, setLastResumeRunId] = useState<string | undefined>(undefined);
  const [lastObservation, setLastObservation] = useState<PerceptionResult | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [activeRun, setActiveRun] = useState<AgentRunRecord | null>(null);
  const [activeInspection, setActiveInspection] = useState<InspectionResult | null>(null);
  const [cfLocation, setCfLocation] = useState("");
  const [cfResult, setCfResult] = useState<CounterfactualResult | null>(null);
  const [showCounterfactual, setShowCounterfactual] = useState(false);
  const [showScopeOptions, setShowScopeOptions] = useState(false);
  const [activeStep, setActiveStep] = useState(0);

  useEffect(() => {
    if (!selectedProjectId) return;
    void argusApi
      .listFixtureObservations(selectedProjectId)
      .then((res) => {
        setFixtures(res.fixtures);
        setSelectedFixture(res.fixtures[0] ?? "");
      })
      .catch(() => setFixtures([]));
  }, [selectedProjectId]);

  useEffect(() => {
    if (!routeInspectionId) return;
    const found = inspections.find((i) => i.inspection_id === routeInspectionId);
    if (found) {
      setActiveInspection(found);
      setActiveStep(3);
    }
  }, [routeInspectionId, inspections]);

  useEffect(() => {
    const urls = files.map((f) => URL.createObjectURL(f));
    setPreviews(urls);
    return () => {
      urls.forEach((u) => URL.revokeObjectURL(u));
    };
  }, [files]);

  const addFiles = (incoming: File[]) => {
    setFiles((prev) => {
      const { nextFiles, addedCount, errors } = validateAndMergeEvidenceFiles(prev, incoming);
      setErr(errors.length > 0 ? errors.join(" ") : null);
      if (addedCount > 0 && activeStep < 1) {
        setActiveStep(1);
      }
      return nextFiles;
    });
  };

  const handleRemoveFile = (index: number) => {
    setFiles((prev) => prev.filter((_, idx) => idx !== index));
    setErr(null);
  };

  const handleReplaceFile = (index: number, replacement: File) => {
    const check = validateAndMergeEvidenceFiles([], [replacement]);
    if (check.errors.length > 0 || check.nextFiles.length === 0) {
      setErr(check.errors.join(" "));
      return;
    }
    setFiles((prev) => prev.map((f, idx) => (idx === index ? check.nextFiles[0] : f)));
    setErr(null);
  };

  const handleClearFiles = () => {
    setFiles([]);
    setErr(null);
  };

  useEffect(() => {
    if (!running) {
      setPipelineStage(0);
      return;
    }
    setPipelineStage(0);
    const id = window.setInterval(() => {
      setPipelineStage((prev) => (prev < PIPELINE_STAGES.length - 1 ? prev + 1 : prev));
    }, 1100);
    return () => window.clearInterval(id);
  }, [running]);

  const handleLoadFixture = async (fixtureName?: string) => {
    const target = fixtureName ?? selectedFixture;
    if (!selectedProjectId || !target) return;
    setSelectedFixture(target);
    setErr(null);
    try {
      const file = await argusApi.fetchFixtureImageAsFile(selectedProjectId, target);
      addFiles([file]);
      notify("Fixture attached", { description: target, tone: "info" });
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Failed to load fixture image");
    }
  };

  const handleCopyJson = async () => {
    if (!activeInspection) return;
    try {
      await navigator.clipboard.writeText(JSON.stringify(activeInspection, null, 2));
      notify("Structured JSON copied", {
        description: `${activeInspection.inspection_id} copied to clipboard`,
      });
    } catch {
      notify("Clipboard unavailable", {
        description: "Use Download JSON to save the inspection output.",
        tone: "error",
      });
    }
  };

  const handleDownloadJson = () => {
    if (!activeInspection) return;
    const blob = new Blob([JSON.stringify(activeInspection, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${activeInspection.inspection_id}_v${activeInspection.result_version}.json`;
    a.click();
    URL.revokeObjectURL(url);
    notify("JSON report downloaded", { description: a.download });
  };

  const handleRunInvestigation = async (resumeRunId?: string) => {
    if (submittingRef.current) return;
    if (!selectedProjectId || files.length === 0) {
      setErr("Attach at least one equipment photograph (JPEG, PNG, or WebP).");
      return;
    }
    submittingRef.current = true;
    setLastResumeRunId(resumeRunId);
    setRunning(true);
    setActiveStep(2);
    setErr(null);
    setCfResult(null);
    try {
      const obs = await argusApi.uploadObservation(selectedProjectId, files, {
        locationMarker,
        assetTagHint,
        notes: objective,
      });
      setLastObservation(obs);

      const run = resumeRunId
        ? await argusApi.resumeAgentRun(selectedProjectId, resumeRunId, {
          observation_ids: [obs.observation_id],
          location_marker: locationMarker.trim() || null,
          asset_tag_hint: assetTagHint.trim() || null,
        })
        : await argusApi.startAgentRun(selectedProjectId, {
          intent,
          objective,
          observation_ids: [obs.observation_id],
          location_marker: locationMarker.trim() || null,
          asset_tag_hint: assetTagHint.trim() || null,
        });

      setActiveRun(run);
      setActiveInspection(run.inspection_result);
      setActiveStep(3);
      await refreshProjectData();
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Investigation failed");
      setActiveStep(1);
    } finally {
      submittingRef.current = false;
      setRunning(false);
    }
  };

  const handleCounterfactual = async () => {
    if (!selectedProjectId || !activeInspection) return;
    const cf = await argusApi.runCounterfactual(selectedProjectId, activeInspection.inspection_id, {
      proposed_location_marker: cfLocation.trim() || null,
    });
    setCfResult(cf);
  };

  return (
    <div className="space-y-5">
      <StepProgress
        steps={STEPS}
        activeIndex={activeStep}
        onStepClick={(idx) => {
          if (!running) setActiveStep(idx);
        }}
      />

      <div className="grid gap-5 lg:grid-cols-12">
        {/* Left: Photo-First Evidence Upload & Optional Scope */}
        <SurfaceCard
          title="Site Check"
          subtitle="Attach an equipment photo or sample, then run verification"
          className="lg:col-span-5"
        >
          <div className="space-y-4 text-xs">
            {/* Drag-and-Drop Evidence Upload & Previews FIRST */}
            <EvidenceDropzone
              files={files}
              previews={previews}
              onAddFiles={addFiles}
              onReplaceFile={handleReplaceFile}
              onRemoveFile={handleRemoveFile}
              onClearFiles={handleClearFiles}
              disabled={running}
            />

            {/* Synthetic Fixture Loader */}
            {fixtures.length > 0 ? (
              <div className="rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/70 p-3">
                <label
                  htmlFor="fixture-select"
                  className="block font-semibold text-[var(--argus-text)]"
                >
                  Demo Site Fixtures
                </label>
                <p className="mt-0.5 text-[11px] text-[var(--argus-muted)]">
                  Click any sample below to attach it in one click, then press Start Investigation.
                </p>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {fixtures.slice(0, 4).map((fx) => (
                    <button
                      key={fx}
                      type="button"
                      disabled={running}
                      onClick={() => void handleLoadFixture(fx)}
                      className="argus-press rounded-lg border border-[var(--argus-border)] bg-[var(--argus-surface)] px-2.5 py-1 text-[11px] font-medium text-[var(--argus-text)] hover:border-indigo-300 hover:text-indigo-700 disabled:opacity-50 dark:hover:text-indigo-300"
                    >
                      + {formatFixtureChipLabel(fx)}
                    </button>
                  ))}
                </div>
                <div className="mt-2.5 flex flex-col gap-2 sm:flex-row">
                  <SelectField
                    id="fixture-select"
                    value={selectedFixture}
                    onChange={(e) => setSelectedFixture(e.target.value)}
                    containerClassName="min-w-0 flex-1"
                    className="rounded-lg font-mono text-[11px]"
                  >
                    <optgroup label="Synthetic Fixtures">
                      {fixtures.map((fx) => (
                        <option key={fx} value={fx}>
                          {fx}
                        </option>
                      ))}
                    </optgroup>
                  </SelectField>
                  <button
                    type="button"
                    onClick={() => void handleLoadFixture()}
                    className="argus-press h-9 shrink-0 rounded-lg border border-indigo-200 bg-indigo-50 px-3 font-semibold text-indigo-700 hover:bg-indigo-100 dark:border-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300"
                  >
                    Attach Fixture
                  </button>
                </div>
              </div>
            ) : null}

            {/* Collapsible Optional Scope & Hints */}
            <div className="rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)]">
              <button
                type="button"
                onClick={() => setShowScopeOptions((prev) => !prev)}
                className="flex w-full items-center justify-between gap-2 px-3.5 py-2.5 text-left"
              >
                <div className="min-w-0">
                  <div className="font-semibold text-[var(--argus-text)]">
                    Inspection Scope &amp; Manual Hints
                  </div>
                  <div className="truncate text-[11px] text-[var(--argus-muted)]">
                    {humanizeStatus(intent)} · {locationMarker || "Auto QR"} ·{" "}
                    {assetTagHint || "Auto Tag"}
                  </div>
                </div>
                {showScopeOptions ? (
                  <ChevronUp className="h-4 w-4 shrink-0 text-[var(--argus-muted)]" />
                ) : (
                  <ChevronDown className="h-4 w-4 shrink-0 text-[var(--argus-muted)]" />
                )}
              </button>

              {showScopeOptions ? (
                <div className="space-y-3 border-t border-[var(--argus-border)] p-3.5">
                  <div>
                    <label
                      htmlFor="insp-intent"
                      className="block font-medium text-[var(--argus-text)]"
                    >
                      Inspection Type
                    </label>
                    <SelectField
                      id="insp-intent"
                      value={intent}
                      onChange={(e) => setIntent(e.target.value)}
                      containerClassName="mt-1.5"
                      className="h-10"
                    >
                      <option value="INSTALLATION_CHECK">Installation Verification</option>
                      <option value="DELIVERY_RECEIVING">Delivery &amp; Receiving</option>
                      <option value="STORAGE_CHECK">Storage Check</option>
                      <option value="GENERAL_OBSERVATION">General Observation</option>
                    </SelectField>
                  </div>

                  <div>
                    <label
                      htmlFor="insp-objective"
                      className="block font-medium text-[var(--argus-text)]"
                    >
                      Objective
                    </label>
                    <input
                      id="insp-objective"
                      type="text"
                      value={objective}
                      onChange={(e) => setObjective(e.target.value)}
                      className="mt-1.5 h-10 w-full rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)] px-3 text-xs text-[var(--argus-text)] focus:border-indigo-500 focus:outline-none"
                    />
                  </div>

                  <div className="grid gap-3 sm:grid-cols-2">
                    <div>
                      <label
                        htmlFor="loc-marker"
                        className="block font-medium text-[var(--argus-text)]"
                      >
                        Zone QR Marker (optional)
                      </label>
                      <input
                        id="loc-marker"
                        type="text"
                        value={locationMarker}
                        onChange={(e) => setLocationMarker(e.target.value)}
                        placeholder="e.g., QR-APEX-F4-PRB"
                        className="mt-1.5 h-10 w-full rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)] px-3 font-mono text-xs text-[var(--argus-text)] focus:border-indigo-500 focus:outline-none"
                      />
                      <p className="mt-1 text-[11px] text-[var(--argus-muted)]">
                        Auto-detected from QR codes in the photo if blank.
                      </p>
                    </div>
                    <div>
                      <label
                        htmlFor="tag-hint"
                        className="block font-medium text-[var(--argus-text)]"
                      >
                        Equipment Tag (optional)
                      </label>
                      <input
                        id="tag-hint"
                        type="text"
                        value={assetTagHint}
                        onChange={(e) => setAssetTagHint(e.target.value)}
                        placeholder="e.g., APEX-CH-401"
                        className="mt-1.5 h-10 w-full rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)] px-3 font-mono text-xs text-[var(--argus-text)] focus:border-indigo-500 focus:outline-none"
                      />
                      <p className="mt-1 text-[11px] text-[var(--argus-muted)]">
                        Auto-read from nameplates &amp; model numbers if blank.
                      </p>
                    </div>
                  </div>
                </div>
              ) : null}
            </div>

            <div className="text-[11px] text-[var(--argus-muted)]">
              Equipment-only photos (max 10 MB, JPEG/PNG/WebP). EXIF &amp; GPS metadata are stripped
              automatically on upload.
            </div>

            {err ? (
              <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3 text-rose-800 dark:border-rose-500/40 dark:bg-rose-950/40 dark:text-rose-200">
                <span className="min-w-0 flex-1">{err}</span>
                {files.length > 0 && !running ? (
                  <button
                    type="button"
                    onClick={() => void handleRunInvestigation(lastResumeRunId)}
                    className="argus-press shrink-0 rounded-lg border border-rose-300 bg-white px-2.5 py-1 text-xs font-semibold text-rose-700 hover:bg-rose-100 dark:border-rose-700 dark:bg-rose-900/40 dark:text-rose-200"
                  >
                    Retry
                  </button>
                ) : null}
              </div>
            ) : null}

            <div className="flex flex-wrap gap-2 pt-1">
              <button
                type="button"
                disabled={running || files.length === 0}
                onClick={() => void handleRunInvestigation()}
                className="argus-press inline-flex min-h-[44px] flex-1 items-center justify-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 font-semibold text-white shadow-xs hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {running ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Verifying Against Records...
                  </>
                ) : (
                  <>
                    <Play className="h-4 w-4" />
                    Start Investigation
                  </>
                )}
              </button>

              {activeRun?.state === "AWAITING_EVIDENCE" ||
              activeRun?.state === "AWAITING_MORE_EVIDENCE" ? (
                <button
                  type="button"
                  disabled={running || files.length === 0}
                  onClick={() => void handleRunInvestigation(activeRun.run_id)}
                  className="argus-press inline-flex min-h-[44px] items-center gap-2 rounded-xl border border-emerald-300 bg-emerald-50 px-4 py-2.5 font-semibold text-emerald-800 hover:bg-emerald-100 disabled:opacity-50 dark:border-emerald-700 dark:bg-emerald-950/40 dark:text-emerald-300"
                >
                  <RotateCcw className="h-4 w-4" />
                  Resume {activeRun.run_id}
                </button>
              ) : null}
            </div>
          </div>
        </SurfaceCard>

        {/* Right: Structured Verification Results */}
        <SurfaceCard
          title="Verification Outcome"
          subtitle="Grounded facts, digital record expectations, findings, and follow-up guidance"
          className="lg:col-span-7"
        >
          {running ? (
            <div className="flex min-h-[320px] flex-col items-center justify-center gap-4 px-4 text-center text-xs">
              <motion.div
                animate={{ scale: [1, 1.06, 1] }}
                transition={{ duration: 1.6, repeat: Infinity, ease: "easeInOut" }}
                className="flex h-12 w-12 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-600 dark:bg-indigo-950/50 dark:text-indigo-300"
              >
                <Sparkles className="h-6 w-6" />
              </motion.div>
              <div>
                <p className="text-sm font-semibold text-[var(--argus-text)]">
                  Running ARGUS Verification Pipeline
                </p>
                <p className="mt-1 max-w-sm text-[var(--argus-muted)]">
                  {PIPELINE_STAGES[pipelineStage]}...
                </p>
              </div>
              <div className="w-full max-w-sm space-y-2 text-left">
                {PIPELINE_STAGES.map((stage, idx) => {
                  const done = idx < pipelineStage;
                  const active = idx === pipelineStage;
                  return (
                    <div
                      key={stage}
                      className={`flex items-center gap-2.5 rounded-xl border px-3 py-2 transition-colors ${
                        active
                          ? "border-indigo-300 bg-indigo-50/70 text-indigo-950 dark:border-indigo-700 dark:bg-indigo-950/40 dark:text-indigo-100"
                          : done
                            ? "border-emerald-200 bg-emerald-50/50 text-emerald-900 dark:border-emerald-800/40 dark:bg-emerald-950/30 dark:text-emerald-200"
                            : "border-[var(--argus-border)] bg-[var(--argus-subtle)]/40 text-[var(--argus-muted)] opacity-60"
                      }`}
                    >
                      {done ? (
                        <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-emerald-600 dark:text-emerald-400" />
                      ) : active ? (
                        <Loader2 className="h-3.5 w-3.5 shrink-0 animate-spin text-indigo-600 dark:text-indigo-400" />
                      ) : (
                        <span className="h-2 w-2 shrink-0 rounded-full bg-current opacity-50" />
                      )}
                      <span className="truncate font-medium">{stage}</span>
                    </div>
                  );
                })}
              </div>
            </div>
          ) : !activeInspection ? (
            <div className="flex min-h-[320px] flex-col items-center justify-center text-center text-xs text-[var(--argus-muted)]">
              <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-[var(--argus-subtle)] text-indigo-600 dark:text-indigo-400">
                <FlaskConical className="h-6 w-6" />
              </div>
              <p className="text-sm font-semibold text-[var(--argus-text)]">
                Ready for Physical Evidence
              </p>
              <p className="mt-1 max-w-sm leading-relaxed">
                Attach a site photo or select a demo fixture on the left, then click{" "}
                <strong>Start Investigation</strong> to see grounded verification results.
              </p>
            </div>
          ) : (
            <motion.div
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.2 }}
              className="space-y-4 text-xs"
            >
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--argus-border)] pb-3">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-mono font-semibold text-indigo-600 dark:text-indigo-400">
                    {activeInspection.inspection_id}
                  </span>
                  <StatusBadge status={activeInspection.status} />
                  {activeRun ? (
                    <span className="rounded-full bg-[var(--argus-subtle)] px-2.5 py-0.5 text-[11px] font-medium text-[var(--argus-muted)]">
                      Agent: {humanizeStatus(activeRun.state)}
                    </span>
                  ) : null}
                  <span className="rounded-full bg-[var(--argus-subtle)] px-2 py-0.5 font-mono text-[11px] text-[var(--argus-muted)]">
                    v{activeInspection.result_version}
                  </span>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-[11px] text-[var(--argus-muted)]">
                    Heuristic score: {activeInspection.confidence_assessment.heuristic_score}{" "}
                    (uncalibrated)
                  </span>
                  <button
                    type="button"
                    onClick={() => void handleCopyJson()}
                    className="argus-press inline-flex items-center gap-1 rounded-lg border border-[var(--argus-border)] bg-[var(--argus-surface)] px-2 py-1 text-[11px] font-medium text-[var(--argus-text)] hover:bg-[var(--argus-subtle)]"
                  >
                    <Copy className="h-3 w-3" />
                    Copy JSON
                  </button>
                  <button
                    type="button"
                    onClick={handleDownloadJson}
                    className="argus-press inline-flex items-center gap-1 rounded-lg border border-[var(--argus-border)] bg-[var(--argus-surface)] px-2 py-1 text-[11px] font-medium text-[var(--argus-text)] hover:bg-[var(--argus-subtle)]"
                  >
                    <Download className="h-3 w-3" />
                    Export
                  </button>
                </div>
              </div>

              <NonClearanceBanner
                disclaimer={activeInspection.safety_disclaimer}
                installationApproved={activeInspection.installation_approved}
              />

              {activeInspection.explanation ? (
                <div className="grid gap-3 rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/60 p-4 sm:grid-cols-2">
                  <div>
                    <div className="font-semibold text-[var(--argus-text)]">Observed on Site</div>
                    <p className="mt-1 leading-relaxed text-[var(--argus-muted)]">
                      {activeInspection.explanation.what_observed}
                    </p>
                  </div>
                  <div>
                    <div className="font-semibold text-[var(--argus-text)]">
                      Project Records Require
                    </div>
                    <p className="mt-1 leading-relaxed text-[var(--argus-muted)]">
                      {activeInspection.explanation.what_records_require}
                    </p>
                  </div>
                  <div>
                    <div className="font-semibold text-[var(--argus-text)]">Discrepancies</div>
                    <p className="mt-1 leading-relaxed text-[var(--argus-muted)]">
                      {activeInspection.explanation.what_differs}
                    </p>
                  </div>
                  <div>
                    <div className="font-semibold text-[var(--argus-text)]">Schedule Impact</div>
                    <p className="mt-1 leading-relaxed text-[var(--argus-muted)]">
                      {activeInspection.explanation.why_it_matters}
                    </p>
                  </div>
                </div>
              ) : null}

              {lastObservation?.quality_reports?.some(
                (q) => q.limitations.length > 0 || q.suggested_actions.length > 0,
              ) ? (
                <div
                  data-testid="photo-quality-guidance"
                  className="rounded-xl border border-amber-200 bg-amber-50/75 p-3.5 text-amber-950 dark:border-amber-700/60 dark:bg-amber-950/30 dark:text-amber-100"
                >
                  <div className="font-semibold">Photo Quality &amp; Capture Guidance</div>
                  <ul className="mt-1.5 list-disc space-y-1 pl-4 text-[11px] opacity-90">
                    {Array.from(
                      new Set(
                        lastObservation.quality_reports.flatMap((q) => [
                          ...q.limitations,
                          ...q.suggested_actions,
                        ]),
                      ),
                    ).map((tip) => (
                      <li key={tip}>{tip}</li>
                    ))}
                  </ul>
                </div>
              ) : null}

              {activeInspection.findings.length > 0 ? (
                <div className="space-y-2">
                  <h3 className="flex items-center gap-1.5 text-sm font-semibold text-rose-700 dark:text-rose-300">
                    <AlertTriangle className="h-4 w-4" />
                    Findings ({activeInspection.findings.length})
                  </h3>
                  {activeInspection.findings.map((f) => (
                    <div
                      key={f.finding_id}
                      className="rounded-xl border border-rose-200 bg-rose-50/70 p-3.5 dark:border-rose-500/35 dark:bg-rose-950/25"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-sm font-semibold text-rose-800 dark:text-rose-200">
                          {humanizeFindingTitle(f.finding_id, f.summary)}
                        </span>
                        <StatusBadge status={f.severity} />
                      </div>
                      <p className="mt-1.5 font-medium text-[var(--argus-text)]">{f.summary}</p>
                      <p className="mt-1 text-[var(--argus-muted)]">
                        Advisory action: {f.recommended_action}
                      </p>
                      <p className="mt-1 font-mono text-[11px] text-[var(--argus-muted)]">
                        {f.finding_id}
                      </p>
                    </div>
                  ))}
                </div>
              ) : null}

              {activeInspection.missing_information.length > 0 ? (
                <div className="space-y-2">
                  <h3 className="text-sm font-semibold text-amber-800 dark:text-amber-300">
                    Additional Evidence Requested ({activeInspection.missing_information.length})
                  </h3>
                  {activeInspection.missing_information.map((req) => (
                    <div
                      key={req.request_id}
                      className="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50/80 p-3 text-amber-950 dark:border-amber-500/35 dark:bg-amber-950/25 dark:text-amber-200"
                    >
                      <ArrowRight className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-600" />
                      <div>
                        <span className="font-mono font-semibold">[{req.priority}]</span>{" "}
                        {req.prompt_for_user}
                      </div>
                    </div>
                  ))}
                </div>
              ) : null}

              {activeInspection.spec_checks.length > 0 ? (
                <div>
                  <h3 className="mb-2 text-sm font-semibold text-[var(--argus-text)]">
                    Specification &amp; Spatial Checks
                  </h3>
                  <div className="grid gap-2.5 sm:grid-cols-2">
                    {activeInspection.spec_checks.map((chk) => (
                      <div
                        key={chk.attribute}
                        className="rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)] p-3"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-mono font-medium text-indigo-600 dark:text-indigo-400">
                            {chk.attribute}
                          </span>
                          <StatusBadge status={chk.status} />
                        </div>
                        <p className="mt-1.5 text-[var(--argus-muted)]">{chk.explanation}</p>
                      </div>
                    ))}
                  </div>
                </div>
              ) : null}

              {/* Collapsible What-If Counterfactual */}
              <div className="rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)]">
                <button
                  type="button"
                  onClick={() => setShowCounterfactual((v) => !v)}
                  className="flex w-full items-center justify-between px-4 py-3 text-left font-semibold text-[var(--argus-text)] hover:bg-[var(--argus-subtle)]/60"
                >
                  <span className="flex items-center gap-2">
                    <SlidersHorizontal className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
                    What-If Location Simulator
                  </span>
                  {showCounterfactual ? (
                    <ChevronUp className="h-4 w-4 text-[var(--argus-muted)]" />
                  ) : (
                    <ChevronDown className="h-4 w-4 text-[var(--argus-muted)]" />
                  )}
                </button>
                {showCounterfactual ? (
                  <div className="border-t border-[var(--argus-border)] p-4">
                    <p className="mb-2 text-[var(--argus-muted)]">
                      Test a hypothetical zone without modifying project records or physical
                      evidence.
                    </p>
                    <div className="flex flex-wrap gap-2">
                      <input
                        type="text"
                        value={cfLocation}
                        onChange={(e) => setCfLocation(e.target.value)}
                        placeholder="Hypothetical location (e.g., LOC-F4-PR-B)"
                        className="h-9 flex-1 rounded-lg border border-[var(--argus-border)] bg-[var(--argus-surface)] px-3 font-mono text-xs text-[var(--argus-text)]"
                      />
                      <button
                        type="button"
                        onClick={() => void handleCounterfactual()}
                        className="argus-press h-9 rounded-lg bg-indigo-600 px-3.5 font-semibold text-white hover:bg-indigo-700"
                      >
                        Simulate
                      </button>
                    </div>
                    {cfResult ? (
                      <div className="mt-3 space-y-1.5 rounded-lg bg-[var(--argus-subtle)] p-3 text-[var(--argus-muted)]">
                        <p className="font-medium text-[var(--argus-text)]">
                          Assumptions: {cfResult.proposed_action}
                        </p>
                        <p className="text-emerald-700 dark:text-emerald-300">
                          <CheckCircle2 className="mr-1 inline h-3.5 w-3.5" />
                          Potentially resolved:{" "}
                          {cfResult.potentially_resolved_findings.join(", ") || "None"}
                        </p>
                        <p className="text-amber-800 dark:text-amber-300">
                          {cfResult.required_human_verification}
                        </p>
                      </div>
                    ) : null}
                  </div>
                ) : null}
              </div>
            </motion.div>
          )}
        </SurfaceCard>
      </div>
    </div>
  );
}
