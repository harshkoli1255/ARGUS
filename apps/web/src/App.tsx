import { MotionConfig } from "framer-motion";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { ArgusProvider } from "./context/ArgusContext";
import { AppShell } from "./components/layout/AppShell";
import { ToastProvider } from "./components/ui/Toast";
import { CommandCenterPage } from "./pages/CommandCenterPage";
import { InvestigatorPage } from "./pages/InvestigatorPage";
import { EvidenceExplorerPage } from "./pages/EvidenceExplorerPage";
import { SiteIntelligencePage } from "./pages/SiteIntelligencePage";
import { EquipmentDetailPage, EquipmentInventoryPage } from "./pages/EquipmentPages";
import {
  AgentConsolePage,
  ResolutionCenterPage,
  ReviewQueuePage,
} from "./pages/OperationsPages";
import {
  EvaluationLabPage,
  IntegrationHubPage,
  ProjectDataPage,
  SettingsPage,
} from "./pages/PlatformPages";

export function App() {
  return (
    <MotionConfig reducedMotion="user">
      <BrowserRouter>
        <ToastProvider>
          <ArgusProvider>
            <AppShell>
            <Routes>
              <Route path="/" element={<CommandCenterPage />} />
              <Route path="/investigate" element={<InvestigatorPage />} />
              <Route path="/investigations/:id" element={<InvestigatorPage />} />
              <Route path="/evidence" element={<EvidenceExplorerPage />} />
              <Route path="/site-intelligence" element={<SiteIntelligencePage />} />
              <Route path="/equipment" element={<EquipmentInventoryPage />} />
              <Route path="/equipment/:assetId" element={<EquipmentDetailPage />} />
              <Route path="/findings" element={<ResolutionCenterPage />} />
              <Route path="/review" element={<ReviewQueuePage />} />
              <Route path="/agent-console" element={<AgentConsolePage />} />
              <Route path="/evaluation" element={<EvaluationLabPage />} />
              <Route path="/integrations" element={<IntegrationHubPage />} />
              <Route path="/project-data" element={<ProjectDataPage />} />
              <Route path="/settings" element={<SettingsPage />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
            </AppShell>
          </ArgusProvider>
        </ToastProvider>
      </BrowserRouter>
    </MotionConfig>
  );
}

export default App;
