import type {
  AgentRunRecord,
  CounterfactualResult,
  DatasetManifest,
  InspectionResult,
  PerceptionResult,
  ProjectContextBundle,
  ProjectSummary,
  ReadinessResponse,
  ReviewQueueItem,
} from "../types/argus";

const RAW_API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? "")
  .trim()
  .replace(/\/+$/, "");

export const API_BASE_URL = RAW_API_BASE_URL || "http://127.0.0.1:8000";

function withDemoHeaders(headers?: HeadersInit): HeadersInit | undefined {
  const token = (import.meta.env.VITE_DEMO_ACCESS_TOKEN ?? "").trim();
  if (!token) return headers;
  const merged = new Headers(headers);
  merged.set("X-ARGUS-Demo-Token", token);
  return merged;
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: withDemoHeaders(init?.headers),
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      if (body?.detail) detail = String(body.detail);
    } catch {
      // ignore non-json error body
    }
    throw new Error(detail);
  }
  return (await res.json()) as T;
}

export const argusApi = {
  getReadiness: (signal?: AbortSignal) =>
    requestJson<ReadinessResponse>("/ready", { signal }),

  listProjects: (signal?: AbortSignal) =>
    requestJson<{ provider: string; projects: ProjectSummary[] }>("/api/v1/projects", {
      signal,
    }),

  getManifest: (signal?: AbortSignal) =>
    requestJson<DatasetManifest>("/api/v1/manifest", { signal }),

  getProjectContext: (projectId: string, signal?: AbortSignal) =>
    requestJson<{ provider: string; context: ProjectContextBundle }>(
      `/api/v1/projects/${encodeURIComponent(projectId)}/context`,
      { signal },
    ),

  listFloorplans: (projectId: string, signal?: AbortSignal) =>
    requestJson<{ project_id: string; floorplans: string[] }>(
      `/api/v1/projects/${encodeURIComponent(projectId)}/floorplans`,
      { signal },
    ),

  getFloorplanSvg: async (projectId: string, filename: string): Promise<string> => {
    const res = await fetch(
      `${API_BASE_URL}/api/v1/projects/${encodeURIComponent(projectId)}/floorplans/${encodeURIComponent(filename)}`,
    );
    if (!res.ok) throw new Error(`Floorplan fetch failed (${res.status})`);
    return res.text();
  },

  listFixtureObservations: (projectId: string, signal?: AbortSignal) =>
    requestJson<{ project_id: string; is_synthetic: boolean; fixtures: string[] }>(
      `/api/v1/projects/${encodeURIComponent(projectId)}/fixture-observations`,
      { signal },
    ),

  fetchFixtureImageAsFile: async (projectId: string, filename: string): Promise<File> => {
    const res = await fetch(
      `${API_BASE_URL}/api/v1/projects/${encodeURIComponent(projectId)}/fixture-observations/${encodeURIComponent(filename)}`,
    );
    if (!res.ok) throw new Error(`Fixture image fetch failed (${res.status})`);
    const blob = await res.blob();
    return new File([blob], filename, { type: "image/png" });
  },

  listObservations: (projectId: string, signal?: AbortSignal) =>
    requestJson<{ project_id: string; count: number; observations: PerceptionResult[] }>(
      `/api/v1/projects/${encodeURIComponent(projectId)}/observations`,
      { signal },
    ),

  uploadObservation: (
    projectId: string,
    files: File[],
    params: { locationMarker?: string; assetTagHint?: string; notes?: string },
  ) => {
    const form = new FormData();
    files.forEach((f) => form.append("files", f));
    if (params.locationMarker?.trim()) form.append("location_marker", params.locationMarker.trim());
    if (params.assetTagHint?.trim()) form.append("asset_tag_hint", params.assetTagHint.trim());
    if (params.notes?.trim()) form.append("notes", params.notes.trim());
    return requestJson<PerceptionResult>(
      `/api/v1/projects/${encodeURIComponent(projectId)}/observations`,
      { method: "POST", body: form },
    );
  },

  listInspections: (projectId: string, signal?: AbortSignal) =>
    requestJson<{ project_id: string; count: number; inspections: InspectionResult[] }>(
      `/api/v1/projects/${encodeURIComponent(projectId)}/inspections`,
      { signal },
    ),

  getInspection: (projectId: string, inspectionId: string) =>
    requestJson<InspectionResult>(
      `/api/v1/projects/${encodeURIComponent(projectId)}/inspections/${encodeURIComponent(inspectionId)}`,
    ),

  runCounterfactual: (
    projectId: string,
    inspectionId: string,
    body: { proposed_location_marker?: string | null; proposed_asset_tag?: string | null },
  ) =>
    requestJson<CounterfactualResult>(
      `/api/v1/projects/${encodeURIComponent(projectId)}/inspections/${encodeURIComponent(inspectionId)}/counterfactual`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      },
    ),

  listAgentRuns: (projectId: string, signal?: AbortSignal) =>
    requestJson<{ project_id: string; count: number; agent_runs: AgentRunRecord[] }>(
      `/api/v1/projects/${encodeURIComponent(projectId)}/agent-runs`,
      { signal },
    ),

  startAgentRun: (
    projectId: string,
    body: {
      intent: string;
      objective: string;
      observation_ids: string[];
      location_marker?: string | null;
      asset_tag_hint?: string | null;
    },
  ) =>
    requestJson<AgentRunRecord>(
      `/api/v1/projects/${encodeURIComponent(projectId)}/agent-runs`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      },
    ),

  resumeAgentRun: (
    projectId: string,
    runId: string,
    body: {
      observation_ids: string[];
      location_marker?: string | null;
      asset_tag_hint?: string | null;
    },
  ) =>
    requestJson<AgentRunRecord>(
      `/api/v1/projects/${encodeURIComponent(projectId)}/agent-runs/${encodeURIComponent(runId)}/resume`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      },
    ),

  getEquipmentHistory: (projectId: string, assetId: string) =>
    requestJson<{
      project_id: string;
      asset_id: string;
      tag_number: string;
      planned_location_id: string;
      last_observed_at: string | null;
      last_reported_location: string | null;
      distinct_locations_observed: string[];
      movement_between_observations: boolean;
      unresolved_discrepancies: string[];
      observation_timeline: Array<Record<string, unknown>>;
      inspection_timeline: Array<Record<string, unknown>>;
      note: string;
    }>(
      `/api/v1/projects/${encodeURIComponent(projectId)}/equipment/${encodeURIComponent(assetId)}/history`,
    ),

  resolveEvidence: (projectId: string, sourceId: string) =>
    requestJson<Record<string, unknown>>(
      `/api/v1/projects/${encodeURIComponent(projectId)}/evidence/${encodeURIComponent(sourceId)}`,
    ),

  listReviewQueue: (projectId: string, signal?: AbortSignal) =>
    requestJson<{ project_id: string; count: number; items: ReviewQueueItem[] }>(
      `/api/v1/projects/${encodeURIComponent(projectId)}/review-queue`,
      { signal },
    ),

  updateReviewStatus: (
    projectId: string,
    reviewId: string,
    status: string,
    reason: string,
  ) =>
    requestJson<ReviewQueueItem>(
      `/api/v1/projects/${encodeURIComponent(projectId)}/review-queue/${encodeURIComponent(reviewId)}/status`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status, reason }),
      },
    ),

  sanitizedImageUrl: (projectId: string, observationId: string, imageId: string) =>
    `${API_BASE_URL}/api/v1/projects/${encodeURIComponent(projectId)}/observations/${encodeURIComponent(observationId)}/images/${encodeURIComponent(imageId)}`,
};
