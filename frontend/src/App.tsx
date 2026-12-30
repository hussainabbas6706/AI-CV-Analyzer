import { AuthProvider, useAuth } from "./auth/AuthContext";
import { CvManager } from "./components/CvManager";
import { LoginPanel } from "./components/LoginPanel";
import { JobsDashboard } from "./components/JobsDashboard";

function AppContent() {
  const { token } = useAuth();
  return token ? (
    <>
      <JobsDashboard />
      <div className="mx-auto -mt-8 max-w-6xl px-6 pb-10">
        <CvManager token={token} />
      </div>
    </>
  ) : (
    <LoginPanel />
  );
}

export default function App() {
  return (
    <AuthProvider>
      <AppContent />
    </AuthProvider>
  );
}
