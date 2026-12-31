import { useState } from "react";

import { AuthProvider, useAuth } from "./auth/AuthContext";
import { CvManager } from "./components/CvManager";
import { EmailCvDashboard } from "./components/EmailCvDashboard";
import { LoginPanel } from "./components/LoginPanel";
import { JobsDashboard } from "./components/JobsDashboard";
import { RankingsDashboard } from "./components/RankingsDashboard";

type Tab = "manage" | "rankings" | "email";

function AppContent() {
  const { token } = useAuth();
  const [jobsVersion, setJobsVersion] = useState(0);
  const [tab, setTab] = useState<Tab>("manage");

  return token ? (
    <div className="min-h-screen bg-slate-950 bg-[radial-gradient(ellipse_at_top,_rgba(6,182,212,0.08),_transparent_50%)] text-slate-100">
      <div className={tab === "manage" ? "block" : "hidden"}>
        <JobsDashboard onJobsChange={() => setJobsVersion((v) => v + 1)} />
      </div>

      <div className="mx-auto max-w-6xl px-6 pt-6">
        <div className="inline-flex flex-wrap rounded-xl border border-slate-800 bg-slate-900/80 p-1">
          <button
            type="button"
            onClick={() => setTab("manage")}
            className={`rounded-lg px-4 py-1.5 text-sm font-medium transition ${
              tab === "manage"
                ? "bg-cyan-500 text-slate-950 shadow-sm"
                : "text-slate-400 hover:text-slate-100"
            }`}
          >
            Jobs & CVs
          </button>
          <button
            type="button"
            onClick={() => setTab("rankings")}
            className={`rounded-lg px-4 py-1.5 text-sm font-medium transition ${
              tab === "rankings"
                ? "bg-cyan-500 text-slate-950 shadow-sm"
                : "text-slate-400 hover:text-slate-100"
            }`}
          >
            Candidate Rankings
          </button>
          <button
            type="button"
            onClick={() => setTab("email")}
            className={`rounded-lg px-4 py-1.5 text-sm font-medium transition ${
              tab === "email"
                ? "bg-cyan-500 text-slate-950 shadow-sm"
                : "text-slate-400 hover:text-slate-100"
            }`}
          >
            Email & CVs
          </button>
        </div>
      </div>

      <div className="mx-auto max-w-6xl px-6 pb-16 pt-6">
        {tab === "manage" ? (
          <CvManager token={token} jobsVersion={jobsVersion} />
        ) : tab === "rankings" ? (
          <RankingsDashboard token={token} jobsVersion={jobsVersion} />
        ) : (
          <EmailCvDashboard token={token} jobsVersion={jobsVersion} />
        )}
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
