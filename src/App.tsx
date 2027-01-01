import { useEffect } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppLayout } from "@/layouts/AppLayout";
import { AuthLayout } from "@/layouts/AuthLayout";
import { AgentsPage } from "@/pages/AgentsPage";
import { AnalyticsPage } from "@/pages/AnalyticsPage";
import { ApiKeysPage } from "@/pages/ApiKeysPage";
import { LoginPage, RegisterPage } from "@/pages/AuthPages";
import { BillingPage } from "@/pages/BillingPage";
import { ConversationsPage } from "@/pages/ConversationsPage";
import { CrmPage } from "@/pages/CrmPage";
import { IntegrationsPage } from "@/pages/IntegrationsPage";
import { KnowledgeBasePage } from "@/pages/KnowledgeBasePage";
import { OverviewPage } from "@/pages/OverviewPage";
import { PlaygroundPage } from "@/pages/PlaygroundPage";
import { SettingsPage } from "@/pages/SettingsPage";
import { SubscriptionsPage } from "@/pages/SubscriptionsPage";
import { TeamPage } from "@/pages/TeamPage";
import { TelecallingPage } from "@/pages/TelecallingPage";
import { UptimePage } from "@/pages/UptimePage";
import { UsersPage } from "@/pages/UsersPage";
import { VoiceBridgePage } from "@/pages/VoiceBridgePage";
import { useAuthStore } from "@/stores/authStore";

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { user, initialized } = useAuthStore();
  if (!initialized) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background text-sm text-muted-foreground">
        Initializing workspace...
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

export function App() {
  const bootstrap = useAuthStore((s) => s.bootstrap);
  const paymentEnabled = useAuthStore((s) => Boolean(s.publicConfig?.payment_enabled));

  useEffect(() => {
    void bootstrap();
  }, [bootstrap]);

  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AuthLayout />}>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
        </Route>

        <Route
          element={
            <ProtectedRoute>
              <AppLayout />
            </ProtectedRoute>
          }
        >
          <Route path="/" element={<OverviewPage />} />
          <Route path="/agents" element={<AgentsPage />} />
          <Route path="/playground" element={<PlaygroundPage />} />
          <Route path="/telecalling" element={<TelecallingPage />} />
          <Route path="/voice-bridge" element={<VoiceBridgePage />} />
          <Route path="/uptime" element={<UptimePage />} />
          <Route path="/crm" element={<CrmPage />} />
          <Route path="/knowledge-base" element={<KnowledgeBasePage />} />
          <Route path="/conversations" element={<ConversationsPage />} />
          <Route path="/analytics" element={<AnalyticsPage />} />
          <Route path="/integrations" element={<IntegrationsPage />} />
          <Route path="/subscriptions" element={<SubscriptionsPage />} />
          <Route path="/users" element={<UsersPage />} />
          <Route path="/team" element={<TeamPage />} />
          <Route path="/api-keys" element={<ApiKeysPage />} />
          {paymentEnabled && <Route path="/billing" element={<BillingPage />} />}
          <Route path="/settings" element={<SettingsPage />} />
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
