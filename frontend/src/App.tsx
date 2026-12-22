import React, { useEffect } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { useAuthStore } from "./store/authStore";
import { AppLayout } from "./layouts/AppLayout";
import { ForgotPasswordPage, LoginPage, RegisterPage } from "./features/authentication/AuthPages";
import { DashboardPage } from "./features/dashboard/DashboardPage";
import { DocumentsPage } from "./features/documents/DocumentsPage";
import { DocumentDetailPage } from "./features/documents/DocumentDetailPage";
import { WorkspacesPage } from "./features/workspaces/WorkspacesPage";
import { AIChatPage } from "./features/ai-chat/AIChatPage";
import { SummariesPage } from "./features/summarization/SummariesPage";
import { ExtractionPage } from "./features/extraction/ExtractionPage";
import { SearchPage } from "./features/search/SearchPage";
import { SharedDocumentsPage } from "./features/collaboration/SharedDocumentsPage";
import { NotificationsPage } from "./features/notifications/NotificationsPage";
import { AnalyticsPage } from "./features/analytics/AnalyticsPage";
import { AuditLogsPage } from "./features/administration/AuditLogsPage";
import { AdministrationPage } from "./features/administration/AdministrationPage";
import { ProfileSettingsPage } from "./features/administration/ProfileSettingsPage";
import { LoadingSpinner } from "./components/UI";

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isLoading, user } = useAuthStore();
  if (isLoading) return <LoadingSpinner label="Verifying session..." />;
  if (!isAuthenticated || (!user && !localStorage.getItem("docubrain_access_token"))) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
}

export function App() {
  const { fetchMe } = useAuthStore();

  useEffect(() => {
    fetchMe();
  }, [fetchMe]);

  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/forgot-password" element={<ForgotPasswordPage />} />
      <Route path="/reset-password" element={<ForgotPasswordPage />} />

      <Route
        path="/"
        element={
          <ProtectedRoute>
            <AppLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="dashboard" element={<DashboardPage />} />
        <Route path="documents" element={<DocumentsPage />} />
        <Route path="documents/:id" element={<DocumentDetailPage />} />
        <Route path="workspaces" element={<WorkspacesPage />} />
        <Route path="chat" element={<AIChatPage />} />
        <Route path="summaries" element={<SummariesPage />} />
        <Route path="extraction" element={<ExtractionPage />} />
        <Route path="search" element={<SearchPage />} />
        <Route path="shared" element={<SharedDocumentsPage />} />
        <Route path="notifications" element={<NotificationsPage />} />
        <Route path="analytics" element={<AnalyticsPage />} />
        <Route path="audit" element={<AuditLogsPage />} />
        <Route path="admin" element={<AdministrationPage />} />
        <Route path="settings" element={<ProfileSettingsPage />} />
        <Route path="profile" element={<ProfileSettingsPage />} />
      </Route>

      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  );
}

export default App;
