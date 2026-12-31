import { useEffect, useMemo, useState } from "react";

import { api, type Job, type RankedCandidate } from "../api/client";

type Props = {
  token: string;
  jobsVersion?: number;
};

type SortKey = "score" | "name" | "date";

function scoreTone(score: number) {
  if (score >= 75) {
    return {
      text: "text-emerald-300",
      bar: "bg-emerald-400",
      badge: "border-emerald-500/30 bg-emerald-500/10 text-emerald-300",
    };
  }
  if (score >= 50) {
    return {
      text: "text-amber-300",
      bar: "bg-amber-400",
      badge: "border-amber-500/30 bg-amber-500/10 text-amber-300",
    };
  }
  return {
    text: "text-rose-300",
    bar: "bg-rose-400",
    badge: "border-rose-500/30 bg-rose-500/10 text-rose-300",
  };
}

function requirementStyle(status: string) {
  switch (status) {
    case "matched":
      return "border-emerald-500/30 bg-emerald-500/10 text-emerald-300";
    case "partial":
      return "border-amber-500/30 bg-amber-500/10 text-amber-300";
    default:
      return "border-rose-500/30 bg-rose-500/10 text-rose-300";
  }
}

export function RankingsDashboard({ token, jobsVersion = 0 }: Props) {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [jobId, setJobId] = useState("");
  const [candidates, setCandidates] = useState<RankedCandidate[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [sortKey, setSortKey] = useState<SortKey>("score");
  const [sortDesc, setSortDesc] = useState(true);
  const [expandedId, setExpandedId] = useState<string | null>(null);

  useEffect(() => {
    void api
      .listJobs(token)
      .then((result) => {
        setJobs(result);
        setJobId((current) =>
          result.some((job) => job.public_id === current) ? current : result[0]?.public_id || "",
        );
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Unable to load jobs"));
  }, [token, jobsVersion]);

  async function loadRankings(selectedJobId: string) {
    if (!selectedJobId) {
      setCandidates([]);
      return;
    }
    setLoading(true);
    setError("");
    try {
      const result = await api.listRankings(token, selectedJobId);
      setCandidates(result);
      setExpandedId(result[0]?.analysis_public_id ?? null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load rankings");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadRankings(jobId);
  }, [jobId, token]);

  const sorted = useMemo(() => {
    const copy = [...candidates];
    copy.sort((a, b) => {
      let cmp = 0;
      if (sortKey === "score") {
        cmp = a.score - b.score;
      } else if (sortKey === "name") {
        const nameA = (a.candidate_name || a.original_filename).toLowerCase();
        const nameB = (b.candidate_name || b.original_filename).toLowerCase();
        cmp = nameA.localeCompare(nameB);
      } else {
        cmp = new Date(a.analyzed_at).getTime() - new Date(b.analyzed_at).getTime();
      }
      return sortDesc ? -cmp : cmp;
    });
    return copy;
  }, [candidates, sortKey, sortDesc]);

  function toggleSort(key: SortKey) {
    if (sortKey === key) {
      setSortDesc((prev) => !prev);
    } else {
      setSortKey(key);
      setSortDesc(key !== "name");
    }
  }

  async function downloadCv(cvPublicId: string) {
    setError("");
    try {
      const { download_url } = await api.getCvDownloadUrl(token, cvPublicId);
      window.open(download_url, "_blank", "noopener,noreferrer");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to download CV");
    }
  }

  return (
    <section className="rounded-xl border border-slate-800 bg-slate-900/70 p-6 shadow-sm">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-cyan-400">
            Explainable Scoring
          </p>
          <h2 className="mt-1 text-2xl font-bold tracking-tight text-white">
            Candidate Rankings
          </h2>
          <p className="mt-1 text-sm text-slate-400">
            AI-assisted suggestions only — never automatically rejects candidates.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <select
            value={jobId}
            onChange={(event) => setJobId(event.target.value)}
            aria-label="Filter rankings by job"
            className="rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2 text-sm text-slate-100 outline-none focus:border-cyan-500"
          >
            {jobs.length === 0 ? (
              <option value="">No jobs yet</option>
            ) : (
              jobs.map((job) => (
                <option key={job.public_id} value={job.public_id}>
                  {job.title}
                </option>
              ))
            )}
          </select>

          <button
            type="button"
            onClick={() => void loadRankings(jobId)}
            disabled={loading || !jobId}
            className="rounded-lg border border-slate-700 bg-slate-800 px-3.5 py-2 text-sm font-medium text-slate-200 transition hover:bg-slate-700 disabled:opacity-45"
          >
            {loading ? "Refreshing..." : "Refresh"}
          </button>
        </div>
      </div>

      <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-4">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-medium uppercase tracking-wider text-slate-500">
            Sort by:
          </span>
          {(["score", "name", "date"] as SortKey[]).map((key) => {
            const active = sortKey === key;
            return (
              <button
                key={key}
                type="button"
                onClick={() => toggleSort(key)}
                className={`rounded-lg border px-3 py-1 text-xs font-medium capitalize transition ${
                  active
                    ? "border-cyan-500/40 bg-cyan-500/15 text-cyan-200"
                    : "border-slate-700 bg-slate-950/60 text-slate-400 hover:text-slate-200"
                }`}
              >
                {key} {active ? (sortDesc ? "↓" : "↑") : ""}
              </button>
            );
          })}
        </div>
        <span className="text-xs text-slate-400">
          {sorted.length} {sorted.length === 1 ? "candidate" : "candidates"} ranked
        </span>
      </div>

      {error && (
        <p className="mt-4 rounded-lg border border-red-500/30 bg-red-950/60 px-4 py-3 text-sm text-red-200">
          {error}
        </p>
      )}

      {loading ? (
        <div className="mt-6 rounded-xl border border-slate-800 bg-slate-950/30 p-10 text-center text-sm text-slate-400">
          Loading ranked candidates...
        </div>
      ) : !jobId ? (
        <div className="mt-6 rounded-xl border border-dashed border-slate-700 bg-slate-950/30 p-10 text-center text-sm text-slate-400">
          Create a job position first to view candidate rankings.
        </div>
      ) : sorted.length === 0 ? (
        <div className="mt-6 rounded-xl border border-dashed border-slate-700 bg-slate-950/30 p-10 text-center">
          <p className="font-medium text-slate-200">No analyzed candidates yet</p>
          <p className="mt-1 text-sm text-slate-400">
            Upload PDF or DOCX CVs for this job in the Jobs & CVs tab to generate AI-assisted rankings.
          </p>
        </div>
      ) : (
        <ul className="mt-5 grid gap-4">
          {sorted.map((candidate, index) => {
            const expanded = expandedId === candidate.analysis_public_id;
            const tone = scoreTone(candidate.score);
            const skills = Array.isArray(candidate.extracted_data?.skills)
              ? (candidate.extracted_data.skills as string[])
              : [];

            return (
              <li
                key={candidate.analysis_public_id}
                className="overflow-hidden rounded-xl border border-slate-800 bg-slate-950/60 transition hover:border-slate-700"
              >
                <div className="flex flex-wrap items-center justify-between gap-4 p-4">
                  <button
                    type="button"
                    onClick={() =>
                      setExpandedId(expanded ? null : candidate.analysis_public_id)
                    }
                    className="flex min-w-0 flex-1 items-center gap-4 text-left"
                  >
                    <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-slate-700 bg-slate-900 text-sm font-bold text-slate-200">
                      #{index + 1}
                    </span>

                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <p className="truncate text-base font-semibold text-white">
                          {candidate.candidate_name || candidate.original_filename}
                        </p>
                        <span className="rounded-full border border-slate-700 bg-slate-900 px-2 py-0.5 text-[11px] uppercase text-slate-400">
                          {candidate.source}
                        </span>
                      </div>
                      <p className="mt-0.5 truncate text-xs text-slate-400">
                        {[
                          candidate.candidate_email,
                          candidate.candidate_phone,
                          candidate.original_filename,
                        ]
                          .filter(Boolean)
                          .join(" · ")}
                      </p>
                    </div>
                  </button>

                  <div className="flex items-center gap-3">
                    <div className="text-right">
                      <span
                        className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-sm font-bold ${tone.badge}`}
                      >
                        {candidate.score.toFixed(0)}/100
                      </span>
                      <div className="mt-1.5 h-1.5 w-24 overflow-hidden rounded-full bg-slate-800">
                        <div
                          className={`h-full rounded-full ${tone.bar}`}
                          style={{ width: `${Math.min(100, Math.max(0, candidate.score))}%` }}
                        />
                      </div>
                    </div>

                    <button
                      type="button"
                      onClick={() => void downloadCv(candidate.cv_public_id)}
                      className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:bg-slate-800"
                    >
                      Download CV
                    </button>

                    <button
                      type="button"
                      onClick={() =>
                        setExpandedId(expanded ? null : candidate.analysis_public_id)
                      }
                      className="rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs text-slate-300 transition hover:bg-slate-800"
                    >
                      {expanded ? "Hide" : "Why?"}
                    </button>
                  </div>
                </div>

                {expanded && (
                  <div className="space-y-4 border-t border-slate-800 bg-slate-900/40 p-5 text-sm">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <p className="text-xs font-semibold uppercase tracking-wider text-cyan-400">
                        AI-Assisted Explanation
                      </p>
                      <span className="text-[11px] text-slate-400">
                        Analyzed {new Date(candidate.analyzed_at).toLocaleString()}
                      </span>
                    </div>

                    <p className="leading-relaxed text-slate-200">
                      {candidate.explanation || "No reasoning summary provided."}
                    </p>

                    {skills.length > 0 && (
                      <div>
                        <p className="text-xs font-medium uppercase tracking-wider text-slate-500">
                          Extracted Skills
                        </p>
                        <div className="mt-2 flex flex-wrap gap-1.5">
                          {skills.map((skill) => (
                            <span
                              key={skill}
                              className="rounded-md border border-cyan-500/20 bg-cyan-500/10 px-2 py-0.5 text-xs text-cyan-200"
                            >
                              {skill}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}

                    {candidate.requirement_results.length > 0 && (
                      <div>
                        <p className="text-xs font-medium uppercase tracking-wider text-slate-500">
                          Per-Requirement Breakdown
                        </p>
                        <div className="mt-2 grid gap-2.5">
                          {candidate.requirement_results.map((req, idx) => (
                            <div
                              key={`${req.requirement_text}-${idx}`}
                              className="rounded-lg border border-slate-800 bg-slate-950/70 p-3"
                            >
                              <div className="flex flex-wrap items-center justify-between gap-2">
                                <div className="flex flex-wrap items-center gap-2">
                                  <span
                                    className={`rounded-full border px-2 py-0.5 text-[11px] font-medium capitalize ${requirementStyle(req.status)}`}
                                  >
                                    {req.status}
                                  </span>
                                  <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] font-medium uppercase text-slate-300">
                                    {req.importance}
                                  </span>
                                  <span className="font-medium text-slate-100">
                                    {req.requirement_text}
                                  </span>
                                </div>
                                <span className="text-xs font-semibold text-slate-300">
                                  {(req.score * 100).toFixed(0)}%
                                </span>
                              </div>
                              <p className="mt-2 text-xs text-slate-300">
                                <span className="text-slate-500">Evidence:</span> {req.evidence}
                              </p>
                              <p className="mt-1 text-xs text-slate-400">
                                <span className="text-slate-500">Reasoning:</span> {req.reasoning}
                              </p>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {Object.keys(candidate.score_breakdown).length > 0 && (
                      <div className="flex flex-wrap gap-3 border-t border-slate-800/80 pt-3">
                        {Object.entries(candidate.score_breakdown).map(([label, value]) => (
                          <div
                            key={label}
                            className="rounded-lg border border-slate-800 bg-slate-950 px-3 py-1.5 text-xs"
                          >
                            <span className="capitalize text-slate-400">{label}: </span>
                            <span className="font-semibold text-slate-100">{String(value)}</span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
