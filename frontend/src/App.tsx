import { useState } from "react";

import { AuthProvider, useAuth } from "./auth/AuthContext";
import { CvManager } from "./components/CvManager";
import { LoginPanel } from "./components/LoginPanel";
import { JobsDashboard } from "./components/JobsDashboard";

function AppContent() {
  const { token } = useAuth();
  const [jobsVersion, setJobsVersion] = useState(0);
  return token ? (
    <div className="min-h-screen bg-slate-950 bg-[radial-gradient(ellipse_at_top,_rgba(6,182,212,0.08),_transparent_50%)] text-slate-100">
      <JobsDashboard onJobsChange={() => setJobsVersion((v) => v + 1)} />
      <div className="mx-auto max-w-6xl px-6 pb-16">
        <CvManager token={token} jobsVersion={jobsVersion} />
      </div>
    </div>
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
