import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  Camera,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Code2,
  Copy,
  Database,
  FileSpreadsheet,
  GitBranch,
  Package,
  Plug,
  QrCode,
  Search,
  Server,
  ShieldCheck,
  Sparkles,
  Truck,
} from "lucide-react";
import { useArgus } from "../context/ArgusContext";
import { useToast } from "../components/ui/Toast";
import { StatusBadge, SurfaceCard } from "../components/ui/Primitives";
import { formatTimestamp, humanizeStatus } from "../utils/labels";

export function EvaluationLabPage() {
  return (
    <div className="space-y-5 text-xs">
      <SurfaceCard
        title="Evaluation Benchmarks (argus-eval-v6.1)"
        subtitle="Preserves Phase 3–6 historical baselines (including original 4/22 Partition C) alongside Phase 6.1 diagnostic & generalization results (2026-12-04)"
      >
        <div className="overflow-x-auto">
          <table className="w-full text-left">
            <thead className="border-b border-[var(--argus-border)] text-[var(--argus-muted)]">
              <tr>
                <th className="py-2.5 pr-4 font-semibold">Partition / Benchmark</th>
                <th className="py-2.5 pr-4 font-semibold">n</th>
                <th className="py-2.5 pr-4 font-semibold">Exact Match / Abstention</th>
                <th className="py-2.5 pr-4 font-semibold">False Verifications</th>
                <th className="py-2.5 font-semibold">Median / P95 Latency · Cost</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--argus-border)] font-mono">
              <tr>
                <td className="py-3 pr-4 font-sans font-medium text-[var(--argus-text)]">
                  Partition A: Original dev_scenarios.json (Dev)
                </td>
                <td className="py-3 pr-4">30</td>
                <td className="py-3 pr-4 text-indigo-600 dark:text-indigo-400">
                  18/30 (60.0%) · 11/13 abstain · 30/30 cites
                </td>
                <td className="py-3 pr-4 text-emerald-700 dark:text-emerald-300">0/23 non-verif</td>
                <td className="py-3">0.892 ms / 1.388 ms · $0.00</td>
              </tr>
              <tr>
                <td className="py-3 pr-4 font-sans font-medium text-[var(--argus-text)]">
                  Partition B: dev_scenarios_v2_corrected.json (Dev)
                </td>
                <td className="py-3 pr-4">30</td>
                <td className="py-3 pr-4 text-indigo-600 dark:text-indigo-400">
                  23/30 (76.7%) · 11/12 abstain · 30/30 cites
                </td>
                <td className="py-3 pr-4 text-emerald-700 dark:text-emerald-300">0/23 non-verif</td>
                <td className="py-3">0.894 ms / 1.114 ms · $0.00</td>
              </tr>
              <tr>
                <td className="py-3 pr-4 font-sans font-medium text-[var(--argus-text)]">
                  Partition C: Original eval_scenarios.json (Preserved)
                </td>
                <td className="py-3 pr-4">22</td>
                <td className="py-3 pr-4 text-amber-700 dark:text-amber-300">
                  4/22 (18.2%) · 4/4 abstain (unwired APEX-SPLIT-* tags)
                </td>
                <td className="py-3 pr-4 text-emerald-700 dark:text-emerald-300">0/17 non-verif</td>
                <td className="py-3">0.683 ms / 0.819 ms · $0.00</td>
              </tr>
              <tr>
                <td className="py-3 pr-4 font-sans font-medium text-[var(--argus-text)]">
                  Partition C2: eval_scenarios_v2_corrected.json (Diagnostic)
                </td>
                <td className="py-3 pr-4">22</td>
                <td className="py-3 pr-4 text-emerald-700 dark:text-emerald-300">
                  22/22 (100.0%) · 8/8 verifiable · 8/8 abstain
                </td>
                <td className="py-3 pr-4 text-emerald-700 dark:text-emerald-300">0/14 non-verif</td>
                <td className="py-3">0.919 ms / 0.969 ms · $0.00</td>
              </tr>
              <tr>
                <td className="py-3 pr-4 font-sans font-medium text-[var(--argus-text)]">
                  Gen-Reg: generalization_regression_v6_1.json (Dev-Authored)
                </td>
                <td className="py-3 pr-4">6</td>
                <td className="py-3 pr-4 text-emerald-700 dark:text-emerald-300">
                  6/6 (100.0%) · 4/4 verifiable · 0 excessive abstain
                </td>
                <td className="py-3 pr-4 text-emerald-700 dark:text-emerald-300">0/2 non-verif</td>
                <td className="py-3">0.158 ms / 0.178 ms · $0.00</td>
              </tr>
              <tr>
                <td className="py-3 pr-4 font-sans font-medium text-[var(--argus-text)]">
                  Partition D: Independent Team Holdout
                </td>
                <td className="py-3 pr-4">Pending</td>
                <td className="py-3 pr-4 text-amber-700 dark:text-amber-300">
                  Harness ready (score_holdout.py) — awaiting blind team inputs
                </td>
                <td className="py-3 pr-4 text-[var(--argus-muted)]">Pending</td>
                <td className="py-3">—</td>
              </tr>
            </tbody>
          </table>
        </div>
      </SurfaceCard>

      <SurfaceCard
        title="Controlled Comparative Benchmark (n=6 Identical Image Cases)"
        subtitle="gemini-2.5-flash ($0.30/1M in, $2.50/1M out paid-tier ref) vs Local & Hybrid ARGUS — 2026-12-04"
      >
        <div className="overflow-x-auto">
          <table className="w-full text-left">
            <thead className="border-b border-[var(--argus-border)] text-[var(--argus-muted)]">
              <tr>
                <th className="py-2.5 pr-4 font-semibold">Configuration</th>
                <th className="py-2.5 pr-4 font-semibold">API Errors</th>
                <th className="py-2.5 pr-4 font-semibold">False Verifications</th>
                <th className="py-2.5 pr-4 font-semibold">Tokens (In / Out)</th>
                <th className="py-2.5 font-semibold">Latency Range</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--argus-border)] font-mono">
              <tr>
                <td className="py-3 pr-4 font-sans font-medium text-[var(--argus-text)]">
                  Config A: Gemini-only (Project JSON)
                </td>
                <td className="py-3 pr-4 text-amber-700 dark:text-amber-300">2/6 (503)</td>
                <td className="py-3 pr-4 text-rose-600 dark:text-rose-400">
                  2/6 (CMP-05, CMP-06 blurred)
                </td>
                <td className="py-3 pr-4">25,181 / 531</td>
                <td className="py-3">1.93 s – 15.44 s</td>
              </tr>
              <tr>
                <td className="py-3 pr-4 font-sans font-medium text-[var(--argus-text)]">
                  Config B: Gemini + Focused Retrieval
                </td>
                <td className="py-3 pr-4 text-amber-700 dark:text-amber-300">3/6 (503)</td>
                <td className="py-3 pr-4 text-[var(--argus-muted)]">0/3 completed</td>
                <td className="py-3 pr-4">9,057 / 443</td>
                <td className="py-3">3.70 s – 7.22 s</td>
              </tr>
              <tr>
                <td className="py-3 pr-4 font-sans font-medium text-[var(--argus-text)]">
                  Config C: Local Deterministic ARGUS
                </td>
                <td className="py-3 pr-4 text-emerald-700 dark:text-emerald-300">0/6</td>
                <td className="py-3 pr-4 text-emerald-700 dark:text-emerald-300">0/6</td>
                <td className="py-3 pr-4">0 / 0 ($0.00)</td>
                <td className="py-3">0.18 s – 0.48 s</td>
              </tr>
              <tr>
                <td className="py-3 pr-4 font-sans font-medium text-[var(--argus-text)]">
                  Config D: Full Hybrid ARGUS + Agent
                </td>
                <td className="py-3 pr-4 text-emerald-700 dark:text-emerald-300">
                  0/6 (fallback on 503)
                </td>
                <td className="py-3 pr-4 text-emerald-700 dark:text-emerald-300">0/6</td>
                <td className="py-3 pr-4">5,860 total (4 live calls)</td>
                <td className="py-3">3.54 s – 16.19 s</td>
              </tr>
            </tbody>
          </table>
        </div>
      </SurfaceCard>
    </div>
  );
}

function classifyMcpTool(name: string): "Context" | "Perception" | "Verification" | "Investigation" {
  if (name.startsWith("get_") && !name.includes("observation") && !name.includes("inspection") && !name.includes("investigation")) {
    return "Context";
  }
  if (name.includes("observation")) return "Perception";
  if (name.includes("investigation") || name.includes("asset_history")) return "Investigation";
  return "Verification";
}

export function IntegrationHubPage() {
  const { readiness } = useArgus();
  const { notify } = useToast();
  const [toolQuery, setToolQuery] = useState("");
  const [selectedCategory, setSelectedCategory] = useState<string>("All");
  const tools = readiness?.mcp_server.implemented_tools ?? [];

  const filteredTools = useMemo(() => {
    const q = toolQuery.trim().toLowerCase();
    return tools.filter((t) => {
      const cat = classifyMcpTool(t);
      const matchesCat = selectedCategory === "All" || cat === selectedCategory;
      const matchesQuery = !q || t.toLowerCase().includes(q) || cat.toLowerCase().includes(q);
      return matchesCat && matchesQuery;
    });
  }, [tools, toolQuery, selectedCategory]);

  const handleCopyTool = async (toolName: string) => {
    try {
      await navigator.clipboard.writeText(toolName);
      notify("MCP tool name copied", { description: toolName });
    } catch {
      notify("Clipboard unavailable", { tone: "error" });
    }
  };

  return (
    <div className="space-y-5 text-xs">
      <SurfaceCard
        title="Kaya AI Amber Integration Readiness"
        subtitle="External MCP client -> ARGUS MCP server -> Shared services -> Grounded result"
        action={<StatusBadge status="AWAITING AUTHORIZED ACCESS" />}
      >
        <div className="grid gap-4 md:grid-cols-3">
          <div className="rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/50 p-4 md:col-span-2">
            <p className="leading-relaxed text-[var(--argus-muted)]">
              ARGUS exposes a Model Context Protocol (MCP) server over{" "}
              <code className="font-mono font-semibold text-indigo-600 dark:text-indigo-400">
                {readiness?.mcp_server.transport ?? "stdio"}
              </code>{" "}
              so Amber or any MCP-compatible agent can discover and invoke ARGUS tools without
              proprietary coupling. Direct Kaya Amber API integration is currently{" "}
              <strong className="text-amber-700 dark:text-amber-300">
                awaiting authorized integration access
              </strong>
              .
            </p>
          </div>
          <div className="flex flex-col justify-between rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/50 p-4">
            <div className="flex items-center gap-2 font-semibold text-[var(--argus-text)]">
              <Plug className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
              Server Endpoint Module
            </div>
            <p className="mt-1 font-mono text-[11px] text-indigo-600 dark:text-indigo-400">
              {readiness?.mcp_server.module ?? "argus.mcp.server"}
            </p>
            <p className="mt-1 text-[11px] text-[var(--argus-muted)]">
              {tools.length} tools callable by external agents
            </p>
          </div>
        </div>
      </SurfaceCard>

      <SurfaceCard
        title={`Registered MCP Tool Inventory (${tools.length} tools)`}
        subtitle="Filter by capability or click any tool to copy its identifier"
      >
        <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex flex-wrap gap-1.5">
            {["All", "Context", "Perception", "Verification", "Investigation"].map((cat) => (
              <button
                key={cat}
                type="button"
                onClick={() => setSelectedCategory(cat)}
                className={`argus-press rounded-lg px-3 py-1.5 text-xs font-medium ${
                  selectedCategory === cat
                    ? "bg-indigo-600 text-white"
                    : "border border-[var(--argus-border)] bg-[var(--argus-surface)] text-[var(--argus-muted)] hover:text-[var(--argus-text)]"
                }`}
              >
                {cat}
              </button>
            ))}
          </div>
          <div className="relative w-full sm:w-64">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[var(--argus-muted)]" />
            <input
              type="text"
              value={toolQuery}
              onChange={(e) => setToolQuery(e.target.value)}
              placeholder="Filter MCP tools..."
              className="h-9 w-full rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)] pl-8 pr-3 text-xs text-[var(--argus-text)] focus:border-indigo-500 focus:outline-none"
            />
          </div>
        </div>

        <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
          {filteredTools.map((t) => (
            <button
              key={t}
              type="button"
              onClick={() => void handleCopyTool(t)}
              className="argus-press flex items-center justify-between gap-2 rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/50 px-3.5 py-2.5 text-left hover:border-indigo-300 dark:hover:border-indigo-500/40"
            >
              <div className="min-w-0">
                <div className="truncate font-mono font-medium text-indigo-700 dark:text-indigo-300">
                  {t}
                </div>
                <div className="mt-0.5 text-[10px] text-[var(--argus-muted)]">
                  {classifyMcpTool(t)} tool
                </div>
              </div>
              <Copy className="h-3.5 w-3.5 shrink-0 text-[var(--argus-muted)]" />
            </button>
          ))}
        </div>
      </SurfaceCard>
    </div>
  );
}

type ProjectTab = "pos" | "specs" | "deliveries" | "schedule";

export function ProjectDataPage() {
  const { context, manifest } = useArgus();
  const [activeTab, setActiveTab] = useState<ProjectTab>("pos");
  const [searchQuery, setSearchQuery] = useState("");
  const [showRawManifest, setShowRawManifest] = useState(false);

  const q = searchQuery.trim().toLowerCase();
  const pos = (context?.purchase_orders ?? []).filter(
    (p) => !q || p.po_number.toLowerCase().includes(q) || p.vendor_name.toLowerCase().includes(q),
  );
  const specs = (context?.specifications ?? []).filter(
    (s) => !q || s.spec_id.toLowerCase().includes(q) || s.title.toLowerCase().includes(q),
  );
  const deliveries = (context?.deliveries ?? []).filter(
    (d) =>
      !q ||
      d.delivery_id.toLowerCase().includes(q) ||
      d.received_location_id.toLowerCase().includes(q) ||
      d.po_id.toLowerCase().includes(q),
  );
  const activities = (context?.schedule_activities ?? []).filter(
    (a) =>
      !q ||
      a.activity_id.toLowerCase().includes(q) ||
      a.name.toLowerCase().includes(q) ||
      a.location_id.toLowerCase().includes(q),
  );

  const tabs: { id: ProjectTab; label: string; count: number; icon: typeof Package }[] = [
    { id: "pos", label: "Purchase Orders", count: context?.purchase_orders.length ?? 0, icon: Package },
    { id: "specs", label: "Specifications", count: context?.specifications.length ?? 0, icon: FileSpreadsheet },
    { id: "deliveries", label: "Deliveries", count: context?.deliveries.length ?? 0, icon: Truck },
    { id: "schedule", label: "Schedule", count: context?.schedule_activities.length ?? 0, icon: GitBranch },
  ];

  return (
    <div className="space-y-5 text-xs">
      <SurfaceCard
        title="Project Records & Provenance"
        subtitle={context?.project.provenance_note ?? "Loading project records..."}
        action={
          <span className="rounded-full bg-indigo-50 px-2.5 py-1 text-[11px] font-semibold text-indigo-700 dark:bg-indigo-500/15 dark:text-indigo-300">
            {context?.project.is_synthetic ? "Synthetic Dataset" : "Project Dataset"}
          </span>
        }
      >
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {tabs.map((tab) => {
            const Icon = tab.icon;
            const active = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => setActiveTab(tab.id)}
                className={`argus-press flex items-center justify-between rounded-xl border p-4 text-left transition-colors ${
                  active
                    ? "border-indigo-500 bg-indigo-50/70 dark:border-indigo-400 dark:bg-indigo-950/40"
                    : "border-[var(--argus-border)] bg-[var(--argus-subtle)]/50 hover:border-indigo-300"
                }`}
              >
                <div>
                  <div className="text-[var(--argus-muted)]">{tab.label}</div>
                  <div className="font-display mt-1 text-2xl font-bold text-[var(--argus-text)]">
                    {tab.count}
                  </div>
                </div>
                <Icon
                  className={`h-5 w-5 ${
                    active ? "text-indigo-600 dark:text-indigo-400" : "text-[var(--argus-muted)]"
                  }`}
                />
              </button>
            );
          })}
        </div>
      </SurfaceCard>

      <SurfaceCard
        title={tabs.find((t) => t.id === activeTab)?.label ?? "Records"}
        subtitle="Search and inspect the digital source-of-truth records used during verification"
        action={
          <div className="relative w-full sm:w-64">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[var(--argus-muted)]" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search records..."
              className="h-9 w-full rounded-xl border border-[var(--argus-border)] bg-[var(--argus-surface)] pl-8 pr-3 text-xs text-[var(--argus-text)] focus:border-indigo-500 focus:outline-none"
            />
          </div>
        }
      >
        {activeTab === "pos" ? (
          <div className="space-y-3">
            {pos.map((po) => (
              <div
                key={po.po_id}
                className="rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/40 p-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <span className="font-mono font-semibold text-indigo-600 dark:text-indigo-400">
                      {po.po_number}
                    </span>{" "}
                    <span className="font-semibold text-[var(--argus-text)]">· {po.vendor_name}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-[11px] text-[var(--argus-muted)]">Issued {po.issued_date}</span>
                    <StatusBadge status={po.status} />
                  </div>
                </div>
                <div className="mt-2.5 grid gap-2 sm:grid-cols-2">
                  {po.lines.map((line) => (
                    <div
                      key={line.line_id}
                      className="rounded-lg border border-[var(--argus-border)] bg-[var(--argus-surface)] px-3 py-2"
                    >
                      <div className="font-medium text-[var(--argus-text)]">{line.item_description}</div>
                      <div className="mt-0.5 font-mono text-[11px] text-[var(--argus-muted)]">
                        {line.expected_model_number} · Qty: {line.ordered_quantity} {line.unit}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        ) : activeTab === "specs" ? (
          <div className="grid gap-3 sm:grid-cols-2">
            {specs.map((spec) => (
              <div
                key={spec.spec_id}
                className="rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/40 p-4"
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="font-mono font-semibold text-indigo-600 dark:text-indigo-400">
                      {spec.spec_id}
                    </div>
                    <div className="mt-0.5 font-semibold text-[var(--argus-text)]">{spec.title}</div>
                  </div>
                  <span className="rounded-full bg-[var(--argus-surface)] px-2 py-0.5 font-mono text-[11px] text-[var(--argus-muted)]">
                    {spec.revision}
                  </span>
                </div>
                <div className="mt-2.5 flex flex-wrap gap-1.5">
                  {Object.entries(spec.attributes).map(([k, v]) => (
                    <span
                      key={k}
                      className="rounded-md border border-[var(--argus-border)] bg-[var(--argus-surface)] px-2 py-0.5 font-mono text-[11px] text-[var(--argus-muted)]"
                    >
                      {k}: <strong className="text-[var(--argus-text)]">{String(v)}</strong>
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        ) : activeTab === "deliveries" ? (
          <div className="divide-y divide-[var(--argus-border)]">
            {deliveries.map((del) => (
              <div key={del.delivery_id} className="flex flex-wrap items-center justify-between gap-2 py-3 first:pt-0 last:pb-0">
                <div>
                  <span className="font-mono font-semibold text-indigo-600 dark:text-indigo-400">
                    {del.delivery_id}
                  </span>{" "}
                  <span className="text-[var(--argus-muted)]">
                    · PO {del.po_id} · Zone <strong className="font-mono text-[var(--argus-text)]">{del.received_location_id}</strong>
                  </span>
                  {del.condition_notes ? (
                    <p className="mt-0.5 text-[11px] text-[var(--argus-muted)]">{del.condition_notes}</p>
                  ) : null}
                </div>
                <div className="text-right">
                  <div className="font-semibold text-[var(--argus-text)]">Qty: {del.received_quantity}</div>
                  <div className="text-[11px] text-[var(--argus-muted)]">{formatTimestamp(del.received_at)}</div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="divide-y divide-[var(--argus-border)]">
            {activities.map((act) => (
              <div key={act.activity_id} className="flex flex-wrap items-center justify-between gap-2 py-3 first:pt-0 last:pb-0">
                <div>
                  <div className="font-semibold text-[var(--argus-text)]">
                    <span className="font-mono text-indigo-600 dark:text-indigo-400">{act.activity_id}</span> · {act.name}
                  </div>
                  <div className="mt-0.5 text-[11px] text-[var(--argus-muted)]">
                    Zone <span className="font-mono">{act.location_id}</span> · {act.planned_start} → {act.planned_end}
                  </div>
                </div>
                <StatusBadge status={act.status} />
              </div>
            ))}
          </div>
        )}
      </SurfaceCard>

      {manifest ? (
        <SurfaceCard
          title="Dataset Manifest & Integrity"
          subtitle={`Version ${manifest.dataset_version} · Seed ${manifest.generation_seed} · ${manifest.file_count} hashed files`}
          action={
            <button
              type="button"
              onClick={() => setShowRawManifest((prev) => !prev)}
              className="argus-press inline-flex items-center gap-1 rounded-lg border border-[var(--argus-border)] bg-[var(--argus-surface)] px-2.5 py-1 text-[11px] font-medium text-[var(--argus-muted)] hover:text-[var(--argus-text)]"
            >
              <Code2 className="h-3.5 w-3.5" />
              {showRawManifest ? "Hide Raw JSON" : "View Raw JSON"}
              {showRawManifest ? <ChevronUp className="h-3 w-3" /> : <ChevronDown className="h-3 w-3" />}
            </button>
          }
        >
          <div className="grid gap-3 sm:grid-cols-3">
            <div className="rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/50 p-3.5">
              <div className="text-[var(--argus-muted)]">Dataset Version</div>
              <div className="mt-1 font-mono text-sm font-semibold text-[var(--argus-text)]">
                {manifest.dataset_version}
              </div>
            </div>
            <div className="rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/50 p-3.5">
              <div className="text-[var(--argus-muted)]">Deterministic Seed</div>
              <div className="mt-1 font-mono text-sm font-semibold text-[var(--argus-text)]">
                {manifest.generation_seed}
              </div>
            </div>
            <div className="rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/50 p-3.5">
              <div className="text-[var(--argus-muted)]">Verified Files</div>
              <div className="mt-1 font-mono text-sm font-semibold text-emerald-600 dark:text-emerald-400">
                {manifest.file_count} SHA-256 hashed
              </div>
            </div>
          </div>

          {showRawManifest ? (
            <pre className="mt-4 max-h-72 overflow-auto rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/60 p-4 font-mono text-[11px] text-[var(--argus-muted)]">
              {JSON.stringify(manifest.projects, null, 2)}
            </pre>
          ) : null}
        </SurfaceCard>
      ) : null}
    </div>
  );
}

export function SettingsPage() {
  const { readiness } = useArgus();
  const { notify } = useToast();
  const [showRawJson, setShowRawJson] = useState(false);

  const geminiReady = Boolean(readiness?.model_provider?.configured);
  const ocrAvailable = Boolean(readiness?.perception_capabilities?.local_ocr?.available);
  const qrAvailable = Boolean(readiness?.perception_capabilities?.qr_decoder?.available);
  const dbConnected = Boolean(readiness?.database?.connected);
  const toolCount = readiness?.mcp_server?.implemented_tools?.length ?? 0;

  const handleCopyConfig = async () => {
    if (!readiness) return;
    try {
      await navigator.clipboard.writeText(JSON.stringify(readiness, null, 2));
      notify("System readiness JSON copied");
    } catch {
      notify("Clipboard unavailable", { tone: "error" });
    }
  };

  return (
    <div className="space-y-5 text-xs">
      {/* Top Health Banner */}
      <SurfaceCard
        title="System Health & Provider Readiness"
        subtitle="Human-readable status of AI reasoning, perception engines, storage, and MCP agent connectivity"
        action={
          readiness ? (
            <StatusBadge status={readiness.status} />
          ) : (
            <span className="text-[var(--argus-muted)]">Checking...</span>
          )
        }
      >
        <div className="grid gap-4 md:grid-cols-2">
          {/* AI Reasoning */}
          <div className="rounded-2xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/40 p-4">
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-center gap-2.5">
                <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-600 text-white">
                  <Sparkles className="h-4 w-4" />
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-[var(--argus-text)]">AI Reasoning Engine</h3>
                  <p className="text-[11px] text-[var(--argus-muted)]">
                    {readiness?.model_provider?.provider_name ?? "google-genai"}
                  </p>
                </div>
              </div>
              <StatusBadge status={geminiReady ? "READY" : "AWAITING"} />
            </div>
            <div className="mt-3 space-y-1.5 border-t border-[var(--argus-border)] pt-3">
              <div className="flex justify-between">
                <span className="text-[var(--argus-muted)]">Active Model</span>
                <span className="font-mono font-semibold text-[var(--argus-text)]">
                  {readiness?.model_provider?.model_name ?? "gemini-2.5-flash"}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-[var(--argus-muted)]">Configuration</span>
                <span className="text-emerald-700 dark:text-emerald-300">
                  {readiness?.model_provider?.reason ?? "Ready"}
                </span>
              </div>
            </div>
          </div>

          {/* Perception Pipeline */}
          <div className="rounded-2xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/40 p-4">
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-center gap-2.5">
                <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-600 text-white">
                  <Camera className="h-4 w-4" />
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-[var(--argus-text)]">Local Perception Pipeline</h3>
                  <p className="text-[11px] text-[var(--argus-muted)]">
                    Deterministic OCR &amp; QR decoding
                  </p>
                </div>
              </div>
              <StatusBadge status={ocrAvailable && qrAvailable ? "READY" : "WARNING"} />
            </div>
            <div className="mt-3 grid grid-cols-2 gap-2 border-t border-[var(--argus-border)] pt-3">
              <div className="rounded-lg border border-[var(--argus-border)] bg-[var(--argus-surface)] px-3 py-2">
                <div className="text-[11px] text-[var(--argus-muted)]">OCR Engine</div>
                <div className="mt-0.5 flex items-center gap-1.5 font-semibold text-[var(--argus-text)]">
                  <CheckCircle2 className={`h-3.5 w-3.5 ${ocrAvailable ? "text-emerald-600" : "text-amber-500"}`} />
                  {humanizeStatus(readiness?.perception_capabilities?.local_ocr?.provider ?? "tesseract")}
                </div>
              </div>
              <div className="rounded-lg border border-[var(--argus-border)] bg-[var(--argus-surface)] px-3 py-2">
                <div className="text-[11px] text-[var(--argus-muted)]">QR Scanner</div>
                <div className="mt-0.5 flex items-center gap-1.5 font-semibold text-[var(--argus-text)]">
                  <QrCode className={`h-3.5 w-3.5 ${qrAvailable ? "text-emerald-600" : "text-amber-500"}`} />
                  {humanizeStatus(readiness?.perception_capabilities?.qr_decoder?.provider ?? "opencv_qr")}
                </div>
              </div>
            </div>
          </div>

          {/* Context & Storage */}
          <div className="rounded-2xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/40 p-4">
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-center gap-2.5">
                <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-sky-600 text-white">
                  <Database className="h-4 w-4" />
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-[var(--argus-text)]">Context &amp; Persistence</h3>
                  <p className="text-[11px] text-[var(--argus-muted)]">
                    Project records &amp; audit trail storage
                  </p>
                </div>
              </div>
              <StatusBadge status={dbConnected ? "READY" : "FAILED"} />
            </div>
            <div className="mt-3 space-y-1.5 border-t border-[var(--argus-border)] pt-3">
              <div className="flex justify-between">
                <span className="text-[var(--argus-muted)]">Database Engine</span>
                <span className="font-mono font-semibold text-[var(--argus-text)]">
                  {readiness?.database?.dialect === "postgresql"
                    ? "PostgreSQL"
                    : readiness?.database?.dialect === "sqlite"
                      ? "SQLite (Local)"
                      : "PostgreSQL / SQLAlchemy"}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-[var(--argus-muted)]">Context Provider</span>
                <span className="font-mono font-semibold text-[var(--argus-text)]">
                  {readiness?.context_provider?.name ?? "local_json_fixture"}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-[var(--argus-muted)]">Projects Loaded</span>
                <span className="font-semibold text-[var(--argus-text)]">
                  {readiness?.context_provider?.projects_loaded ?? 0} projects
                </span>
              </div>
            </div>
          </div>

          {/* MCP Agent Server */}
          <div className="rounded-2xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/40 p-4">
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-center gap-2.5">
                <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-slate-800 text-white dark:bg-slate-700">
                  <Server className="h-4 w-4" />
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-[var(--argus-text)]">MCP Agent Server</h3>
                  <p className="text-[11px] text-[var(--argus-muted)]">
                    {readiness?.mcp_server?.module ?? "argus.mcp.server"}
                  </p>
                </div>
              </div>
              <Link
                to="/integrations"
                className="rounded-lg border border-indigo-200 bg-indigo-50 px-2.5 py-1 text-[11px] font-semibold text-indigo-700 hover:bg-indigo-100 dark:border-indigo-700 dark:bg-indigo-950/50 dark:text-indigo-300"
              >
                Explore {toolCount} Tools
              </Link>
            </div>
            <div className="mt-3 space-y-1.5 border-t border-[var(--argus-border)] pt-3">
              <div className="flex justify-between">
                <span className="text-[var(--argus-muted)]">Transport</span>
                <span className="font-mono font-semibold text-[var(--argus-text)]">
                  {readiness?.mcp_server?.transport ?? "stdio"}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-[var(--argus-muted)]">Privacy Guard</span>
                <span className="inline-flex items-center gap-1 text-emerald-700 dark:text-emerald-300">
                  <ShieldCheck className="h-3.5 w-3.5" /> Secrets never exposed to browser
                </span>
              </div>
            </div>
          </div>
        </div>
      </SurfaceCard>

      {/* Collapsible Developer JSON */}
      <SurfaceCard
        title="Developer Diagnostics"
        subtitle="Raw readiness payload for debugging or automated health checks"
        action={
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => void handleCopyConfig()}
              className="argus-press inline-flex items-center gap-1 rounded-lg border border-[var(--argus-border)] bg-[var(--argus-surface)] px-2.5 py-1 text-[11px] font-medium text-[var(--argus-text)] hover:bg-[var(--argus-subtle)]"
            >
              <Copy className="h-3 w-3" />
              Copy JSON
            </button>
            <button
              type="button"
              onClick={() => setShowRawJson((prev) => !prev)}
              className="argus-press inline-flex items-center gap-1 rounded-lg border border-[var(--argus-border)] bg-[var(--argus-surface)] px-2.5 py-1 text-[11px] font-medium text-[var(--argus-muted)] hover:text-[var(--argus-text)]"
            >
              <Code2 className="h-3 w-3" />
              {showRawJson ? "Hide Raw JSON" : "Show Raw JSON"}
              {showRawJson ? <ChevronUp className="h-3 w-3" /> : <ChevronDown className="h-3 w-3" />}
            </button>
          </div>
        }
      >
        {showRawJson ? (
          <pre className="max-h-96 overflow-auto rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/60 p-4 font-mono text-[11px] text-[var(--argus-muted)]">
            {JSON.stringify(readiness, null, 2)}
          </pre>
        ) : (
          <p className="text-[var(--argus-muted)]">
            Raw configuration JSON is collapsed by default. Click <strong>Show Raw JSON</strong>{" "}
            above if you need to inspect the exact API response.
          </p>
        )}
      </SurfaceCard>
    </div>
  );
}
