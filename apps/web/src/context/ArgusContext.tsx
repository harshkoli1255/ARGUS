import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { argusApi } from "../api/client";
import type {
  AgentRunRecord,
  DatasetManifest,
  InspectionResult,
  PerceptionResult,
  ProjectContextBundle,
  ProjectSummary,
  ReadinessResponse,
  ReviewQueueItem,
} from "../types/argus";

interface ArgusContextValue {
  readiness: ReadinessResponse | null;
  projects: ProjectSummary[];
  selectedProjectId: string;
  selectProject: (projectId: string) => void;
  context: ProjectContextBundle | null;
  manifest: DatasetManifest | null;
  observations: PerceptionResult[];
  inspections: InspectionResult[];
  agentRuns: AgentRunRecord[];
  reviewQueue: ReviewQueueItem[];
  loading: boolean;
  error: string | null;
  refreshAll: () => Promise<void>;
  refreshProjectData: () => Promise<void>;
}

const ArgusContext = createContext<ArgusContextValue | null>(null);

export function ArgusProvider({ children }: { children: ReactNode }) {
  const [readiness, setReadiness] = useState<ReadinessResponse | null>(null);
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState<string>("");
  const [context, setContext] = useState<ProjectContextBundle | null>(null);
  const [manifest, setManifest] = useState<DatasetManifest | null>(null);
  const [observations, setObservations] = useState<PerceptionResult[]>([]);
  const [inspections, setInspections] = useState<InspectionResult[]>([]);
  const [agentRuns, setAgentRuns] = useState<AgentRunRecord[]>([]);
  const [reviewQueue, setReviewQueue] = useState<ReviewQueueItem[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const loadProjectScoped = useCallback(async (projectId: string, signal?: AbortSignal) => {
    if (!projectId) return;
    const [ctxRes, obsRes, inspRes, runsRes, revRes] = await Promise.all([
      argusApi.getProjectContext(projectId, signal),
      argusApi.listObservations(projectId, signal),
      argusApi.listInspections(projectId, signal),
      argusApi.listAgentRuns(projectId, signal),
      argusApi.listReviewQueue(projectId, signal),
    ]);
    setContext(ctxRes.context);
    setObservations(obsRes.observations ?? []);
    setInspections(inspRes.inspections ?? []);
    setAgentRuns(runsRes.agent_runs ?? []);
    setReviewQueue(revRes.items ?? []);
  }, []);

  const refreshAll = useCallback(async () => {
    const controller = new AbortController();
    setLoading(true);
    setError(null);
    try {
      const [readyData, projData, manifestData] = await Promise.all([
        argusApi.getReadiness(controller.signal),
        argusApi.listProjects(controller.signal),
        argusApi.getManifest(controller.signal).catch(() => null),
      ]);
      setReadiness(readyData);
      const list = projData.projects ?? [];
      setProjects(list);
      setManifest(manifestData);

      const targetId =
        selectedProjectId && list.some((p) => p.project_id === selectedProjectId)
          ? selectedProjectId
          : list[0]?.project_id ?? "";
      setSelectedProjectId(targetId);
      if (targetId) {
        await loadProjectScoped(targetId, controller.signal);
      }
    } catch (err) {
      if ((err as Error).name !== "AbortError") {
        setError(err instanceof Error ? err.message : "Failed to connect to ARGUS backend");
        setReadiness(null);
      }
    } finally {
      setLoading(false);
    }
  }, [loadProjectScoped, selectedProjectId]);

  const refreshProjectData = useCallback(async () => {
    if (!selectedProjectId) return;
    await loadProjectScoped(selectedProjectId);
  }, [loadProjectScoped, selectedProjectId]);

  const selectProject = useCallback(
    (projectId: string) => {
      if (projectId === selectedProjectId) return;
      // Immediately clear project-scoped state to prevent cross-project data leakage
      setContext(null);
      setObservations([]);
      setInspections([]);
      setAgentRuns([]);
      setReviewQueue([]);
      setSelectedProjectId(projectId);
      void loadProjectScoped(projectId).catch((err) => {
        setError(err instanceof Error ? err.message : "Failed to switch project");
      });
    },
    [loadProjectScoped, selectedProjectId],
  );

  useEffect(() => {
    void refreshAll();
  }, [refreshAll]);

  return (
    <ArgusContext.Provider
      value={{
        readiness,
        projects,
        selectedProjectId,
        selectProject,
        context,
        manifest,
        observations,
        inspections,
        agentRuns,
        reviewQueue,
        loading,
        error,
        refreshAll,
        refreshProjectData,
      }}
    >
      {children}
    </ArgusContext.Provider>
  );
}

export function useArgus() {
  const ctx = useContext(ArgusContext);
  if (!ctx) throw new Error("useArgus must be used within ArgusProvider");
  return ctx;
}
