import { useEffect, useState } from "react";

import { api, type Criteria, type Job } from "../api/client";
import { useAuth } from "../auth/AuthContext";
import { JobCriteriaForm } from "./JobCriteriaForm";

type JobsDashboardProps = {
  onJobsChange?: () => void;
};

export function JobsDashboard({ onJobsChange }: JobsDashboardProps) {
  const { token, logout } = useAuth();
  const [jobs, setJobs] = useState<Job[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [editing, setEditing] = useState<Job | null | undefined>(undefined);

  async function loadJobs() {
    if (!token) return;
    setLoading(true);
    setError("");
    try {
      setJobs(await api.listJobs(token));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load jobs");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadJobs();
  }, [token]);

  async function save(title: string, description: string, criteria: Criteria) {
    if (!token) return;
    setBusy(true);
    setError("");
    try {
      if (editing) {
        await api.updateJob(token, editing.public_id, title, description || null, criteria);
      } else {
        await api.createJob(token, title, description || null, criteria);
      }
      setEditing(undefined);
      await loadJobs();
      onJobsChange?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to save job");
    } finally {
      setBusy(false);
    }
  }

  async function remove(publicId: string) {
    if (!token) return;
    setBusy(true);
    setError("");
    try {
      await api.deleteJob(token, publicId);
      await loadJobs();
      onJobsChange?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to delete job");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="text-slate-100">
      <header className="sticky top-0 z-10 border-b border-slate-800/80 bg-slate-950/80 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-br from-cyan-400 to-sky-600 text-sm font-bold text-slate-950 shadow-sm shadow-cyan-500/20">
              CV
            </div>
            <div>
              <p className="text-sm font-semibold tracking-tight text-slate-100">AI CV Analyzer</p>
              <p className="text-xs text-slate-400">Recruiter Screening Workspace</p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <span className="hidden rounded-full border border-cyan-500/20 bg-cyan-500/10 px-2.5 py-1 text-xs font-medium text-cyan-300 sm:inline-flex">
              AI-assisted · No auto-reject
            </span>
            <button
              onClick={logout}
              className="rounded-lg border border-slate-700 bg-slate-900 px-3.5 py-1.5 text-sm font-medium text-slate-200 transition hover:border-slate-600 hover:bg-slate-800"
            >
              Sign out
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-6 pb-8 pt-10">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-widest text-cyan-400">Positions</p>
            <h1 className="mt-1.5 text-3xl font-bold tracking-tight text-white">Job Criteria</h1>
            <p className="mt-1 text-sm text-slate-400">
              Configure mandatory and preferred requirements to evaluate incoming CVs.
            </p>
          </div>
          {editing === undefined && (
            <button
              onClick={() => setEditing(null)}
              className="rounded-lg bg-cyan-500 px-4 py-2 text-sm font-semibold text-slate-950 shadow-sm shadow-cyan-500/20 transition hover:bg-cyan-400"
            >
              + Create job
            </button>
          )}
        </div>

        {error && (
          <p className="mt-6 rounded-lg border border-red-500/30 bg-red-950/60 px-4 py-3 text-sm text-red-200">
            {error}
          </p>
        )}

        {editing !== undefined && (
          <section className="mt-6">
            <JobCriteriaForm
              initialJob={editing ?? undefined}
              busy={busy}
              onCancel={() => setEditing(undefined)}
              onSubmit={save}
            />
          </section>
        )}

        <section className="mt-6">
          {loading ? (
            <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-8 text-center text-sm text-slate-400">
              Loading job positions...
            </div>
          ) : jobs.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-700 bg-slate-900/40 p-10 text-center">
              <p className="font-medium text-slate-200">No job positions yet</p>
              <p className="mt-1 text-sm text-slate-400">
                Create your first job position to start uploading and analyzing CVs.
              </p>
            </div>
          ) : (
            <div className="grid gap-4">
              {jobs.map((job) => (
                <article
                  key={job.public_id}
                  className="rounded-xl border border-slate-800 bg-slate-900/70 p-6 shadow-sm transition hover:border-slate-700"
                >
                  <div className="flex flex-wrap items-start justify-between gap-4">
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2.5">
                        <h2 className="text-lg font-semibold text-white">{job.title}</h2>
                        <span className="rounded-full border border-cyan-500/25 bg-cyan-500/10 px-2.5 py-0.5 text-xs font-medium text-cyan-300">
                          v{job.criteria?.version ?? "—"}
                        </span>
                      </div>
                      <p className="mt-1 text-sm text-slate-400">
                        {job.description || "No description provided."}
                      </p>
                    </div>
                    <div className="flex gap-2">
                      <button
                        onClick={() => setEditing(job)}
                        className="rounded-lg border border-slate-700 bg-slate-800/60 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:bg-slate-800"
                      >
                        Edit
                      </button>
                      <button
                        onClick={() => void remove(job.public_id)}
                        disabled={busy}
                        className="rounded-lg border border-red-500/30 bg-red-950/40 px-3 py-1.5 text-xs font-medium text-red-200 transition hover:bg-red-950 disabled:opacity-50"
                      >
                        Delete
                      </button>
                    </div>
                  </div>

                  {job.criteria && (
                    <div className="mt-5 grid gap-4 border-t border-slate-800/80 pt-4 text-sm sm:grid-cols-2 lg:grid-cols-4">
                      <div>
                        <p className="text-xs font-medium uppercase tracking-wider text-slate-500">
                          Experience
                        </p>
                        <p className="mt-1.5 font-medium text-slate-200">
                          {job.criteria.criteria.minimum_years_experience}+ years
                        </p>
                      </div>
                      <div>
                        <p className="text-xs font-medium uppercase tracking-wider text-slate-500">
                          Required
                        </p>
                        <div className="mt-1.5 flex flex-wrap gap-1.5">
                          {job.criteria.criteria.required_skills.length > 0 ? (
                            job.criteria.criteria.required_skills.map((skill) => (
                              <span
                                key={skill}
                                className="rounded-md border border-cyan-500/20 bg-cyan-500/10 px-2 py-0.5 text-xs text-cyan-200"
                              >
                                {skill}
                              </span>
                            ))
                          ) : (
                            <span className="text-xs text-slate-500">None</span>
                          )}
                        </div>
                      </div>
                      <div>
                        <p className="text-xs font-medium uppercase tracking-wider text-slate-500">
                          Preferred
                        </p>
                        <div className="mt-1.5 flex flex-wrap gap-1.5">
                          {job.criteria.criteria.preferred_skills.length > 0 ? (
                            job.criteria.criteria.preferred_skills.map((skill) => (
                              <span
                                key={skill}
                                className="rounded-md border border-indigo-500/20 bg-indigo-500/10 px-2 py-0.5 text-xs text-indigo-200"
                              >
                                {skill}
                              </span>
                            ))
                          ) : (
                            <span className="text-xs text-slate-500">None</span>
                          )}
                        </div>
                      </div>
                      <div>
                        <p className="text-xs font-medium uppercase tracking-wider text-slate-500">
                          Not Required
                        </p>
                        <div className="mt-1.5 flex flex-wrap gap-1.5">
                          {job.criteria.criteria.not_required.length > 0 ? (
                            job.criteria.criteria.not_required.map((skill) => (
                              <span
                                key={skill}
                                className="rounded-md border border-slate-700 bg-slate-800/60 px-2 py-0.5 text-xs text-slate-400"
                              >
                                {skill}
                              </span>
                            ))
                          ) : (
                            <span className="text-xs text-slate-500">None</span>
                          )}
                        </div>
                      </div>
                    </div>
                  )}
                </article>
              ))}
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
