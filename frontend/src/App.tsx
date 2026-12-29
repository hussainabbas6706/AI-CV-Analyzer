import { AuthProvider, useAuth } from "./auth/AuthContext";
import { LoginPanel } from "./components/LoginPanel";
import { JobsDashboard } from "./components/JobsDashboard";

function AppContent() {
  const { token } = useAuth();
  return token ? <JobsDashboard /> : <LoginPanel />;
}

export default function App() {
  return (
    <AuthProvider>
      <AppContent />
    </AuthProvider>
  );
}
