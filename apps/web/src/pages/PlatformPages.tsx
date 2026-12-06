import { useArgus } from "../context/ArgusContext";
import { StatusBadge, SurfaceCard } from "../components/ui/Primitives";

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

export function IntegrationHubPage() {
  const { readiness } = useArgus();
  const tools = readiness?.mcp_server.implemented_tools ?? [];

  return (
    <div className="space-y-5 text-xs">
      <SurfaceCard
        title="Kaya AI Amber Integration Readiness"
        subtitle="External MCP client -> ARGUS MCP server -> Shared services -> Grounded result"
        action={<StatusBadge status="AWAITING AUTHORIZED ACCESS" />}
      >
        <p className="leading-relaxed text-[var(--argus-muted)]">
          ARGUS exposes a real Model Context Protocol (MCP) server over{" "}
          <code className="font-mono font-semibold text-indigo-600 dark:text-indigo-400">
            {readiness?.mcp_server.transport ?? "stdio"}
          </code>{" "}
          so Amber can discover and invoke ARGUS tools without proprietary coupling. Direct Kaya
          Amber API integration is currently{" "}
          <strong className="text-amber-700 dark:text-amber-300">
            awaiting authorized integration access
          </strong>
          .
        </p>
      </SurfaceCard>

      <SurfaceCard
        title={`Registered MCP Tool Inventory (${tools.length} tools)`}
        subtitle={`Module: ${readiness?.mcp_server.module ?? "argus.mcp.server"}`}
      >
        <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
          {tools.map((t) => (
            <div
              key={t}
              className="rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/50 px-3.5 py-2.5 font-mono font-medium text-indigo-700 dark:text-indigo-300"
            >
              {t}
            </div>
          ))}
        </div>
      </SurfaceCard>
    </div>
  );
}

export function ProjectDataPage() {
  const { context, manifest } = useArgus();

  return (
    <div className="space-y-5 text-xs">
      <SurfaceCard
        title="Project Data & Provenance"
        subtitle={context?.project.provenance_note ?? "Loading..."}
      >
        <div className="grid gap-3 sm:grid-cols-3">
          <div className="rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/50 p-4">
            <div className="text-[var(--argus-muted)]">Purchase Orders</div>
            <div className="font-display mt-1 text-xl font-bold text-[var(--argus-text)]">
              {context?.purchase_orders.length ?? 0}
            </div>
          </div>
          <div className="rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/50 p-4">
            <div className="text-[var(--argus-muted)]">Specifications</div>
            <div className="font-display mt-1 text-xl font-bold text-[var(--argus-text)]">
              {context?.specifications.length ?? 0}
            </div>
          </div>
          <div className="rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/50 p-4">
            <div className="text-[var(--argus-muted)]">Deliveries</div>
            <div className="font-display mt-1 text-xl font-bold text-[var(--argus-text)]">
              {context?.deliveries.length ?? 0}
            </div>
          </div>
        </div>
      </SurfaceCard>

      {manifest ? (
        <SurfaceCard
          title="Dataset Manifest"
          subtitle={`Version ${manifest.dataset_version} · Seed ${manifest.generation_seed} · ${manifest.file_count} hashed files`}
        >
          <pre className="max-h-72 overflow-auto rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/60 p-4 font-mono text-[11px] text-[var(--argus-muted)]">
            {JSON.stringify(manifest.projects, null, 2)}
          </pre>
        </SurfaceCard>
      ) : null}
    </div>
  );
}

export function SettingsPage() {
  const { readiness } = useArgus();
  return (
    <SurfaceCard
      title="System Configuration & Provider Status"
      subtitle="Non-sensitive runtime configuration (secrets are never exposed to frontend bundles)"
    >
      <pre className="overflow-auto rounded-xl border border-[var(--argus-border)] bg-[var(--argus-subtle)]/60 p-4 font-mono text-[11px] text-[var(--argus-muted)]">
        {JSON.stringify(readiness, null, 2)}
      </pre>
    </SurfaceCard>
  );
}
