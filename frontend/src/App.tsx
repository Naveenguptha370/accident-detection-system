import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './contexts/AuthContext';
import { ThemeProvider } from './contexts/ThemeContext';
import { AppLayout } from './layouts/AppLayout';
import { LoadingState } from './components/UI';
import { LandingPage } from './pages/LandingPage';
import { LoginPage } from './pages/LoginPage';
import { RegisterPage } from './pages/RegisterPage';
import { AdminDashboardPage } from './pages/AdminDashboardPage';
import { LiveMonitoringPage } from './pages/LiveMonitoringPage';
import { CamerasPage } from './pages/CamerasPage';
import { CameraDetailsPage } from './pages/CameraDetailsPage';
import { AccidentDetectionPage } from './pages/AccidentDetectionPage';
import { IncidentMapPage } from './pages/IncidentMapPage';
import { IncidentDetailsPage } from './pages/IncidentDetailsPage';
import { IncidentVerificationPage } from './pages/IncidentVerificationPage';
import { ResponderDashboardPage } from './pages/ResponderDashboardPage';
import { IncidentHistoryPage } from './pages/IncidentHistoryPage';
import { NotificationCenterPage } from './pages/NotificationCenterPage';
import { AnalyticsDashboardPage } from './pages/AnalyticsDashboardPage';
import { UserManagementPage } from './pages/UserManagementPage';
import { SettingsPage } from './pages/SettingsPage';
import { ProfilePage } from './pages/ProfilePage';
import { ReportsPage } from './pages/ReportsPage';
import { NotFoundPage } from './pages/NotFoundPage';

const ProtectedRoute: React.FC<{ children: React.ReactElement }> = ({ children }) => {
  const { user, loading } = useAuth();
  if (loading) return <LoadingState label="Verifying session..." />;
  if (!user) return <Navigate to="/login" replace />;
  return children;
};

export const App: React.FC = () => (
  <ThemeProvider>
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />

          <Route element={<ProtectedRoute><AppLayout /></ProtectedRoute>}>
            <Route path="/dashboard" element={<AdminDashboardPage />} />
            <Route path="/monitoring" element={<LiveMonitoringPage />} />
            <Route path="/cameras" element={<CamerasPage />} />
            <Route path="/cameras/:id" element={<CameraDetailsPage />} />
            <Route path="/detection" element={<AccidentDetectionPage />} />
            <Route path="/map" element={<IncidentMapPage />} />
            <Route path="/incidents/:id" element={<IncidentDetailsPage />} />
            <Route path="/verification" element={<IncidentVerificationPage />} />
            <Route path="/responder" element={<ResponderDashboardPage />} />
            <Route path="/history" element={<IncidentHistoryPage />} />
            <Route path="/notifications" element={<NotificationCenterPage />} />
            <Route path="/analytics" element={<AnalyticsDashboardPage />} />
            <Route path="/users" element={<UserManagementPage />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="/profile" element={<ProfilePage />} />
            <Route path="/reports" element={<ReportsPage />} />
          </Route>

          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  </ThemeProvider>
);

export default App;
