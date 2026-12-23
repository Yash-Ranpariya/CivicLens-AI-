import React, { Suspense, lazy } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { ToastProvider } from "./context/ToastContext";
import { LandingPage } from "./pages/LandingPage";

const AuthPage = lazy(() => import("./pages/AuthPage").then((m) => ({ default: m.AuthPage })));
const CitizenDashboardPage = lazy(() =>
  import("./pages/CitizenDashboardPage").then((m) => ({ default: m.CitizenDashboardPage }))
);
const ReportComplaintPage = lazy(() =>
  import("./pages/ReportComplaintPage").then((m) => ({ default: m.ReportComplaintPage }))
);
const ComplaintsListPage = lazy(() =>
  import("./pages/ComplaintsListPage").then((m) => ({ default: m.ComplaintsListPage }))
);
const ComplaintDetailPage = lazy(() =>
  import("./pages/ComplaintDetailPage").then((m) => ({ default: m.ComplaintDetailPage }))
);
const AdminDashboardPage = lazy(() =>
  import("./pages/AdminDashboardPage").then((m) => ({ default: m.AdminDashboardPage }))
);
const MapExplorerPage = lazy(() =>
  import("./pages/MapExplorerPage").then((m) => ({ default: m.MapExplorerPage }))
);
const AiInspectorPage = lazy(() =>
  import("./pages/AiInspectorPage").then((m) => ({ default: m.AiInspectorPage }))
);
const AiAssistantPage = lazy(() =>
  import("./pages/AiAssistantPage").then((m) => ({ default: m.AiAssistantPage }))
);
const ProfilePage = lazy(() =>
  import("./pages/ProfilePage").then((m) => ({ default: m.ProfilePage }))
);

function RouteFallback() {
  return (
    <div className="min-h-screen bg-[#F6F5F0] flex items-center justify-center text-sm text-[#727873]">
      Loading workspace...
    </div>
  );
}

function ProtectedRoute({
  children,
  adminOnly = false,
}: {
  children: React.ReactNode;
  adminOnly?: boolean;
}) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen bg-[#F6F5F0] flex items-center justify-center text-sm text-[#727873]">
        Verifying session...
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  if (adminOnly && user.role !== "admin") return <Navigate to="/dashboard" replace />;
  return <>{children}</>;
}

export function App() {
  return (
    <ToastProvider>
      <AuthProvider>
        <BrowserRouter>
          <Suspense fallback={<RouteFallback />}>
            <Routes>
              <Route path="/" element={<LandingPage />} />
              <Route path="/login" element={<AuthPage mode="login" />} />
              <Route path="/register" element={<AuthPage mode="register" />} />

              <Route
                path="/dashboard"
                element={
                  <ProtectedRoute>
                    <CitizenDashboardPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/report"
                element={
                  <ProtectedRoute>
                    <ReportComplaintPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/complaints"
                element={
                  <ProtectedRoute>
                    <ComplaintsListPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/complaints/:id"
                element={
                  <ProtectedRoute>
                    <ComplaintDetailPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/map"
                element={
                  <ProtectedRoute>
                    <MapExplorerPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/ai-inspector"
                element={
                  <ProtectedRoute>
                    <AiInspectorPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/assistant"
                element={
                  <ProtectedRoute>
                    <AiAssistantPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/profile"
                element={
                  <ProtectedRoute>
                    <ProfilePage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin"
                element={
                  <ProtectedRoute adminOnly>
                    <AdminDashboardPage />
                  </ProtectedRoute>
                }
              />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </Suspense>
        </BrowserRouter>
      </AuthProvider>
    </ToastProvider>
  );
}

export default App;
