import { useEffect, useState } from "react";

import { api, type Criteria, type Job } from "../api/client";
import { useAuth } from "../auth/AuthContext";
import { JobCriteriaForm } from "./JobCriteriaForm";

export function JobsDashboard() {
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
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to delete job");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="min-h-screen bg-slate-950 px-6 py-10 text-slate-100">
      <div className="mx-auto max-w-6xl">
        <header className="flex items-center justify-between">
          <div>
            <p className="text-sm font-semibold uppercase tracking-wider text-cyan-300">Recruiter dashboard</p>
            <h1 className="mt-2 text-3xl font-bold">Job criteria</h1>
          </div>
          <button onClick={logout} className="rounded-md border border-slate-700 px-4 py-2">Sign out</button>
        </header>

        {error && <p className="mt-6 rounded-md bg-red-950 p-3 text-red-200">{error}</p>}

        <section className="mt-8">
          {editing !== undefined ? (
            <JobCriteriaForm
              initialJob={editing ?? undefined}
              busy={busy}
              onCancel={() => setEditing(undefined)}
              onSubmit={save}
            />
          ) : (
            <button onClick={() => setEditing(null)} className="rounded-md bg-cyan-500 px-4 py-2 font-semibold text-slate-950">
              Create job
            </button>
          )}
        </section>

        <section className="mt-8">
          {loading ? (
            <p className="text-slate-400">Loading jobs...</p>
          ) : jobs.length === 0 ? (
            <p className="rounded-xl border border-slate-700 p-6 text-slate-400">No jobs configured yet.</p>
          ) : (
            <div className="grid gap-4">
              {jobs.map((job) => (
                <article key={job.public_id} className="rounded-xl border border-slate-700 bg-slate-900 p-5">
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <h2 className="text-xl font-semibold">{job.title}</h2>
                      <p className="mt-1 text-sm text-slate-400">{job.description || "No description"}</p>
                      <p className="mt-3 text-sm text-cyan-300">
                        Criteria version {job.criteria?.version ?? "not configured"}
                      </p>
                    </div>
                    <div className="flex gap-2">
                      <button onClick={() => setEditing(job)} className="rounded-md border border-slate-700 px-3 py-2">Edit</button>
                      <button onClick={() => void remove(job.public_id)} disabled={busy} className="rounded-md border border-red-700 px-3 py-2 text-red-200">Delete</button>
                    </div>
                  </div>
                  {job.criteria && (
                    <div className="mt-4 grid gap-3 text-sm sm:grid-cols-2">
                      <p>Minimum experience: {job.criteria.criteria.minimum_years_experience} years</p>
                      <p>Required skills: {job.criteria.criteria.required_skills.join(", ") || "None"}</p>
                      <p>Preferred skills: {job.criteria.criteria.preferred_skills.join(", ") || "None"}</p>
                      <p>Not required: {job.criteria.criteria.not_required.join(", ") || "None"}</p>
                    </div>
                  )}
                </article>
              ))}
            </div>
          )}
        </section>
      </div>
    </main>
  );
}
