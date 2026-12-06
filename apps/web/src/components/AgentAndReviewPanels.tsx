export interface AgentRunRecord {
  run_id: string;
  project_id: string;
  inspection_id: string | null;
  intent: string;
  objective: string;
  state: string;
  observation_ids: string[];
  known_facts: Record<string, unknown>;
  unresolved_facts: string[];
  tool_history: Array<{
    step_id: string;
    tool_name: string;
    duration_ms: number;
    status: string;
    from_state: string;
    to_state: string;
    policy_reason: string;
  }>;
  pending_evidence_requests: Array<{
    request_id: string;
    prompt_for_user: string;
    priority: string;
  }>;
  budget_used: {
    tool_calls: number;
    evidence_cycles: number;
    elapsed_ms: number;
    total_tokens: number;
    estimated_cost_usd: number;
  };
  recommended_actions: Array<{
    action_id: string;
    description: string;
    priority: number;
    suggested_role: string;
    human_approval_required: boolean;
  }>;
}

export interface ReviewQueueItem {
  review_id: string;
  inspection_id: string;
  run_id: string | null;
  status: string;
  reason_needed: string;
  related_findings: string[];
  resolution_notes: string | null;
  engineering_clearance_granted: boolean;
}

export function AgentConsolePanel({
  runs,
  activeRun,
  onSelectRun,
}: {
  runs: AgentRunRecord[];
  activeRun: AgentRunRecord | null;
  onSelectRun: (run: AgentRunRecord) => void;
}) {
  return (
    <div className="mt-4 space-y-4 text-xs">
      {runs.length === 0 && !activeRun ? (
        <p className="text-slate-400">
          No agent investigations executed yet. Upload evidence in New Inspection and click
          &ldquo;Start ARGUS Investigation&rdquo;.
        </p>
      ) : null}

      {runs.length > 0 ? (
        <div className="flex flex-wrap gap-2">
          {runs.map((r) => (
            <button
              key={r.run_id}
              type="button"
              onClick={() => onSelectRun(r)}
              className={`rounded border px-2.5 py-1 font-mono ${
                activeRun?.run_id === r.run_id
                  ? "border-cyan-500 bg-cyan-500/20 text-cyan-200"
                  : "border-slate-800 bg-slate-900 text-slate-400"
              }`}
            >
              {r.run_id} · {r.state}
            </button>
          ))}
        </div>
      ) : null}

      {activeRun ? (
        <div className="space-y-4 rounded border border-slate-800 bg-slate-950/60 p-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-2">
            <div>
              <span className="font-mono text-cyan-400">{activeRun.run_id}</span>
              <span className="ml-2 rounded bg-slate-800 px-2 py-0.5 font-semibold text-slate-200">
                {activeRun.state}
              </span>
            </div>
            <span className="text-slate-400">
              Tools: {activeRun.budget_used.tool_calls} · Cycles:{" "}
              {activeRun.budget_used.evidence_cycles} · Elapsed:{" "}
              {activeRun.budget_used.elapsed_ms} ms
            </span>
          </div>

          <div>
            <h4 className="font-semibold text-slate-300">Tool Execution Timeline</h4>
            <div className="mt-2 space-y-1.5">
              {activeRun.tool_history.map((step) => (
                <div
                  key={step.step_id}
                  className="rounded border border-slate-800 bg-slate-900/60 p-2"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-cyan-300">
                      {step.step_id} · {step.tool_name}
                    </span>
                    <span className="text-slate-400">
                      {step.status} · {step.duration_ms} ms
                    </span>
                  </div>
                  <p className="mt-1 text-slate-400">{step.policy_reason}</p>
                </div>
              ))}
            </div>
          </div>

          {activeRun.recommended_actions.length > 0 ? (
            <div>
              <h4 className="font-semibold text-slate-300">Recommended Actions (Advisory)</h4>
              <div className="mt-2 space-y-1.5">
                {activeRun.recommended_actions.map((act) => (
                  <div
                    key={act.action_id}
                    className="rounded border border-slate-800 bg-slate-900/50 p-2"
                  >
                    <span className="font-mono text-amber-300">
                      P{act.priority} [{act.suggested_role}]
                    </span>{" "}
                    <span className="text-slate-200">{act.description}</span>
                  </div>
                ))}
              </div>
            </div>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}

export function ReviewQueuePanel({
  items,
  onUpdateStatus,
}: {
  items: ReviewQueueItem[];
  onUpdateStatus: (reviewId: string, status: string, reason: string) => Promise<void>;
}) {
  return (
    <div className="mt-4 space-y-3 text-xs">
      {items.length === 0 ? (
        <p className="text-slate-400">No items currently in the human-review queue.</p>
      ) : (
        items.map((item) => (
          <div
            key={item.review_id}
            className="rounded border border-slate-800 bg-slate-950/60 p-3"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-mono text-cyan-300">{item.review_id}</span>
              <span className="rounded bg-slate-800 px-2 py-0.5 text-slate-200">
                {item.status}
              </span>
            </div>
            <p className="mt-1 text-slate-200">{item.reason_needed}</p>
            <p className="mt-1 text-slate-400">
              Inspection: <code>{item.inspection_id}</code> · Clearance granted:{" "}
              <code>{String(item.engineering_clearance_granted)}</code>
            </p>
            {item.status === "OPEN" ? (
              <div className="mt-2 flex gap-2">
                <button
                  type="button"
                  onClick={() =>
                    void onUpdateStatus(
                      item.review_id,
                      "ACKNOWLEDGED",
                      "Acknowledged by site supervisor via UI",
                    )
                  }
                  className="rounded border border-cyan-500/40 bg-cyan-500/10 px-2.5 py-1 text-cyan-300 hover:bg-cyan-500/20"
                >
                  Acknowledge
                </button>
                <button
                  type="button"
                  onClick={() =>
                    void onUpdateStatus(
                      item.review_id,
                      "REVIEWED",
                      "Reviewed and logged for field follow-up (not engineering clearance)",
                    )
                  }
                  className="rounded border border-emerald-500/40 bg-emerald-500/10 px-2.5 py-1 text-emerald-300 hover:bg-emerald-500/20"
                >
                  Mark Reviewed
                </button>
              </div>
            ) : null}
          </div>
        ))
      )}
    </div>
  );
}
