import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "./App";

function mockBackendFetch() {
  return vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
    const url = String(input);
    if (url.endsWith("/ready")) {
      return new Response(
        JSON.stringify({
          status: "ready",
          database: { connected: true },
          context_provider: { name: "local_json_fixture", projects_loaded: 2 },
          perception_capabilities: {
            local_ocr: { available: true, provider: "tesseract" },
            qr_decoder: { available: true, provider: "opencv_qr" },
            degraded_local_mode: false,
          },
          model_provider: {
            provider_name: "google-genai",
            model_name: "gemini-2.5-flash",
            configured: true,
            reason: "API key configured; ready for live requests.",
          },
          mcp_server: {
            module: "argus.mcp.server",
            transport: "stdio",
            implemented_tools: ["get_project_context", "start_investigation"],
          },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      );
    }
    if (url.endsWith("/api/v1/projects")) {
      return new Response(
        JSON.stringify({
          provider: "local_json_fixture",
          projects: [
            {
              project_id: "PROJECT-APEX",
              name: "Project APEX — Synthetic Data Center Campus",
              facility_type: "Hyperscale Data Center (Synthetic)",
              is_synthetic: true,
              provenance_note: "Synthetic fixture.",
            },
            {
              project_id: "PROJECT-MERIDIAN",
              name: "Project MERIDIAN — Synthetic Regional Hospital Wing",
              facility_type: "Healthcare Facility (Synthetic)",
              is_synthetic: true,
              provenance_note: "Synthetic fixture.",
            },
          ],
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      );
    }
    if (url.includes("/PROJECT-MERIDIAN/context")) {
      return new Response(
        JSON.stringify({
          provider: "local_json_fixture",
          context: {
            project: {
              project_id: "PROJECT-MERIDIAN",
              name: "Project MERIDIAN — Synthetic Regional Hospital Wing",
              facility_type: "Healthcare Facility (Synthetic)",
              is_synthetic: true,
              provenance_note: "Synthetic fixture.",
            },
            assets: [],
            locations: [],
            purchase_orders: [],
            specifications: [],
            documents: [],
            deliveries: [],
            schedule_activities: [],
            evidence_registry: [],
          },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      );
    }
    if (url.includes("/PROJECT-APEX/context")) {
      return new Response(
        JSON.stringify({
          provider: "local_json_fixture",
          context: {
            project: {
              project_id: "PROJECT-APEX",
              name: "Project APEX — Synthetic Data Center Campus",
              facility_type: "Hyperscale Data Center (Synthetic)",
              is_synthetic: true,
              provenance_note: "Synthetic fixture.",
            },
            assets: [
              {
                asset_id: "ASSET-APEX-CH-401",
                project_id: "PROJECT-APEX",
                tag_number: "APEX-CH-401",
                name: "Synthetic Chiller",
                category: "Chiller",
                manufacturer: "Synthetic Thermal",
                model_number: "SYNTH-CHX-1200",
                serial_number: "SN-401",
                planned_location_id: "LOC-F4-PR-B",
                last_known_location_id: "LOC-F4-PR-B",
                spec_id: "SPEC-CH-REV-B",
                po_line_id: "PO-LINE-001",
                status: "DELIVERED_TO_ZONE",
                attributes: {},
              },
            ],
            locations: [],
            purchase_orders: [],
            specifications: [],
            documents: [],
            deliveries: [],
            schedule_activities: [],
            evidence_registry: [],
          },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      );
    }
    if (url.includes("/observations")) {
      return new Response(JSON.stringify({ observations: [] }), { status: 200 });
    }
    if (url.includes("/inspections")) {
      return new Response(JSON.stringify({ inspections: [] }), { status: 200 });
    }
    if (url.includes("/agent-runs")) {
      return new Response(
        JSON.stringify({
          agent_runs: [
            {
              run_id: "RUN-UI-001",
              project_id: "PROJECT-APEX",
              inspection_id: "INSP-001",
              intent: "INSTALLATION_CHECK",
              objective: "Verify chiller",
              state: "COMPLETED",
              observation_ids: [],
              known_facts: {},
              unresolved_facts: [],
              tool_history: [
                {
                  step_id: "STEP-001",
                  tool_name: "validate_inputs",
                  started_at: "2026-12-04T00:00:00Z",
                  ended_at: "2026-12-04T00:00:00Z",
                  duration_ms: 1.2,
                  input_summary: {},
                  output_summary: {},
                  status: "ok",
                  evidence_ids: [],
                  from_state: "CREATED",
                  to_state: "VALIDATING_INPUT",
                  policy_reason: "Validate project scope.",
                },
              ],
              pending_evidence_requests: [],
              budget_used: {
                tool_calls: 1,
                evidence_cycles: 0,
                elapsed_ms: 1.2,
                total_tokens: 0,
                estimated_cost_usd: 0,
                cache_hits: 0,
              },
              result_versions: [1],
              inspection_result: null,
              recommended_actions: [],
              created_at: "2026-12-04T00:00:00Z",
              updated_at: "2026-12-04T00:00:00Z",
            },
          ],
        }),
        { status: 200 },
      );
    }
    if (url.includes("/review-queue")) {
      return new Response(
        JSON.stringify({
          items: [
            {
              review_id: "REV-UI-001",
              project_id: "PROJECT-APEX",
              inspection_id: "INSP-001",
              run_id: "RUN-UI-001",
              status: "OPEN",
              reason_needed: "Location mismatch requires review.",
              related_findings: [],
              evidence_references: [],
              current_uncertainty: "",
              available_actions: [],
              resolution_notes: null,
              engineering_clearance_granted: false,
              audit_history: [],
              created_at: "2026-12-04T00:00:00Z",
              updated_at: "2026-12-04T00:00:00Z",
            },
          ],
        }),
        { status: 200 },
      );
    }
    return new Response(JSON.stringify({}), { status: 200 });
  });
}

describe("ARGUS Phase 5 Enterprise Product UI", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders Command Center, switches projects, and navigates across Agent Console, Review, Eval Lab & Integration Hub", async () => {
    window.history.pushState({}, "", "/");
    mockBackendFetch();
    render(<App />);

    await waitFor(() => {
      expect(
        screen.getByRole("heading", { name: /Project APEX — Synthetic Data Center Campus/ }),
      ).toBeInTheDocument();
    });

    // Navigate to Agent Activity
    fireEvent.click(screen.getByText("Agent Activity"));
    expect(await screen.findByText(/RUN-UI-001/)).toBeInTheDocument();
    expect(screen.getByText(/Validate project scope/)).toBeInTheDocument();

    // Navigate to Review Queue
    fireEvent.click(screen.getByText(/Review Queue/));
    expect((await screen.findAllByText("REV-UI-001")).length).toBeGreaterThan(0);

    // Navigate to Benchmarks & Integrations
    fireEvent.click(screen.getByText("Benchmarks"));
    expect(await screen.findByText(/23\/30 \(76\.7%\)/)).toBeInTheDocument();

    fireEvent.click(screen.getByText("Integrations"));
    expect(await screen.findByText("Awaiting Authorized Access")).toBeInTheDocument();

    // Switch project and confirm state updates cleanly
    const select = screen.getByLabelText("Active Project");
    fireEvent.change(select, { target: { value: "PROJECT-MERIDIAN" } });
    fireEvent.click(screen.getAllByText("Overview")[0]);
    await waitFor(() => {
      expect(screen.getByLabelText("Active Project")).toHaveValue("PROJECT-MERIDIAN");
    });
  });

  it("displays error banner when backend is unreachable", async () => {
    window.history.pushState({}, "", "/");
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new Error("Connection refused"));
    render(<App />);
    expect(await screen.findByText("Unable to complete request")).toBeInTheDocument();
    expect(screen.getByText("Connection refused")).toBeInTheDocument();
  });
});
