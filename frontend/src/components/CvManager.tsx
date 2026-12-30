import { useEffect, useState, type ChangeEvent } from "react";

import { api, type CvAnalysis, type CvFile, type Job } from "../api/client";

type CvManagerProps = {
  token: string;
  jobsVersion?: number;
};

function statusStyles(status: CvFile["processing_status"]) {
  switch (status) {
    case "processed":
      return "border-emerald-500/30 bg-emerald-500/10 text-emerald-300";
    case "processing":
      return "border-sky-500/30 bg-sky-500/10 text-sky-300";
    case "failed":
      return "border-rose-500/30 bg-rose-500/10 text-rose-300";
    default:
      return "border-amber-500/30 bg-amber-500/10 text-amber-300";
  }
}

function scoreColor(score: number) {
  if (score >= 75) return { text: "text-emerald-300", bar: "bg-emerald-400", bg: "border-emerald-500/20 bg-emerald-950/30" };
  if (score >= 50) return { text: "text-amber-300", bar: "bg-amber-400", bg: "border-amber-500/20 bg-amber-950/30" };
  return { text: "text-rose-300", bar: "bg-rose-400", bg: "border-rose-500/20 bg-rose-950/30" };
}

export function CvManager({ token, jobsVersion = 0 }: CvManagerProps) {
  const [files, setFiles] = useState<File[]>([]);
  const [uploaded, setUploaded] = useState<CvFile[]>([]);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [jobId, setJobId] = useState("");
  const [analyses, setAnalyses] = useState<Record<string, CvAnalysis>>({});
  const [missingAnalyses, setMissingAnalyses] = useState<Record<string, boolean>>({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    void api.listCvs(token)
      .then(setUploaded)
      .catch((err) => setError(err instanceof Error ? err.message : "Unable to load CVs"));
  }, [token]);

  useEffect(() => {
    void api.listJobs(token)
      .then((result) => {
        setJobs(result);
        setJobId((current) =>
          result.some((job) => job.public_id === current) ? current : result[0]?.public_id || "",
        );
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Unable to load jobs"));
  }, [token, jobsVersion]);

  useEffect(() => {
    const active = uploaded.some(
      (cv) => cv.processing_status === "pending" || cv.processing_status === "processing",
    );
    if (!active) return;
    const timer = window.setInterval(() => {
      void api.listCvs(token)
        .then(setUploaded)
        .catch((err) => setError(err instanceof Error ? err.message : "Unable to refresh CVs"));
    }, 3000);
    return () => window.clearInterval(timer);
  }, [uploaded, token]);

  useEffect(() => {
    const processed = uploaded.filter(
      (cv) =>
        cv.processing_status === "processed" &&
        !analyses[cv.public_id] &&
        !missingAnalyses[cv.public_id],
    );
    processed.forEach((cv) => {
      void api.getCvAnalysis(token, cv.public_id)
        .then((analysis) =>
          setAnalyses((current) => ({ ...current, [cv.public_id]: analysis })),
        )
        .catch((err) => {
          const message = err instanceof Error ? err.message : "Unable to load CV analysis";
          if (message.toLowerCase().includes("not found")) {
            setMissingAnalyses((current) => ({ ...current, [cv.public_id]: true }));
            return;
          }
          setError(message);
        });
    });
  }, [uploaded, analyses, missingAnalyses, token]);

  function selectFiles(event: ChangeEvent<HTMLInputElement>) {
    setFiles(Array.from(event.target.files ?? []));
  }

  async function upload() {
    if (files.length === 0 || !jobId) return;
    setBusy(true);
    setError("");
    try {
      const result = await api.uploadCvs(token, files, jobId);
      setUploaded((current) => [...result, ...current]);
      setFiles([]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to upload CVs");
    } finally {
      setBusy(false);
    }
  }

  async function download(publicId: string) {
    setError("");
    try {
      const result = await api.getCvDownloadUrl(token, publicId);
      window.open(result.download_url, "_blank", "noopener,noreferrer");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to download CV");
    }
  }

  async function remove(publicId: string) {
    setError("");
    try {
      await api.deleteCv(token, publicId);
      setUploaded((current) => current.filter((cv) => cv.public_id !== publicId));
      setAnalyses((current) => {
        const next = { ...current };
        delete next[publicId];
        return next;
      });
      setMissingAnalyses((current) => {
        const next = { ...current };
        delete next[publicId];
        return next;
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to delete CV");
    }
  }

  async function retry(publicId: string) {
    setError("");
    try {
      const refreshed = await api.retryCv(token, publicId);
      setMissingAnalyses((current) => {
        const next = { ...current };
        delete next[publicId];
        return next;
      });
      setUploaded((current) =>
        current.map((cv) => (cv.public_id === publicId ? refreshed : cv)),
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to retry CV");
    }
  }

  return (
    <section className="rounded-xl border border-slate-800 bg-slate-900/70 p-6 shadow-sm">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-cyan-400">Screening</p>
          <h2 className="mt-1 text-2xl font-bold tracking-tight text-white">CV Files</h2>
          <p className="mt-1 text-sm text-slate-400">
            Upload PDF or DOCX CVs to evaluate them asynchronously against your selected job.
          </p>
        </div>
        <span className="rounded-full border border-slate-700 bg-slate-950/60 px-3 py-1 text-xs text-slate-400">
          {uploaded.length} {uploaded.length === 1 ? "file" : "files"}
        </span>
      </div>

      <div className="mt-5 rounded-xl border border-dashed border-slate-700 bg-slate-950/50 p-4">
        <div className="flex flex-wrap items-center gap-3">
          <label className="flex min-w-[220px] flex-1 cursor-pointer items-center gap-3 rounded-lg border border-slate-700/80 bg-slate-900 px-3.5 py-2.5 text-sm text-slate-300 transition hover:border-cyan-500/50 hover:text-white">
            <span className="rounded bg-slate-800 px-2 py-0.5 text-xs font-medium text-cyan-300">
              Browse
            </span>
            <span className="truncate">
              {files.length === 0
                ? "Select PDF or DOCX files..."
                : files.length === 1
                  ? files[0].name
                  : `${files.length} files selected`}
            </span>
            <input
              type="file"
              accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
              multiple
              onChange={selectFiles}
              className="sr-only"
            />
          </label>

          <select
            value={jobId}
            onChange={(event) => setJobId(event.target.value)}
            className="rounded-lg border border-slate-700 bg-slate-900 px-3.5 py-2.5 text-sm text-slate-100 outline-none transition focus:border-cyan-500"
            aria-label="Job position"
          >
            {jobs.length === 0 ? (
              <option value="">Create a job first</option>
            ) : (
              jobs.map((job) => (
                <option key={job.public_id} value={job.public_id}>{job.title}</option>
              ))
            )}
          </select>

          <button
            type="button"
            onClick={() => void upload()}
            disabled={busy || files.length === 0 || !jobId}
            className="rounded-lg bg-cyan-500 px-5 py-2.5 text-sm font-semibold text-slate-950 shadow-sm shadow-cyan-500/20 transition hover:bg-cyan-400 disabled:cursor-not-allowed disabled:opacity-45"
          >
            {busy ? "Uploading..." : "Upload CVs"}
          </button>
        </div>
      </div>

      {error && (
        <p className="mt-4 rounded-lg border border-red-500/30 bg-red-950/60 px-4 py-3 text-sm text-red-200">
          {error}
        </p>
      )}

      {uploaded.length === 0 ? (
        <div className="mt-5 rounded-xl border border-slate-800/80 bg-slate-950/30 p-8 text-center text-sm text-slate-400">
          No CVs uploaded yet. Choose a PDF or DOCX above to run AI-assisted screening.
        </div>
      ) : (
        <ul className="mt-5 grid gap-3">
          {uploaded.map((cv) => {
            const analysis = analyses[cv.public_id];
            const score = analysis?.score ?? 0;
            const tone = scoreColor(score);
            return (
              <li
                key={cv.public_id}
                className="rounded-xl border border-slate-800 bg-slate-950/50 p-4 transition hover:border-slate-700"
              >
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="min-w-0 flex-1">
                    <p className="truncate font-medium text-slate-100">{cv.original_filename}</p>
                    <p className="mt-0.5 text-xs text-slate-400">
                      {Math.ceil(cv.size_bytes / 1024)} KB · {cv.source}
                    </p>
                  </div>

                  <div className="flex items-center gap-2">
                    <span
                      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium capitalize ${statusStyles(cv.processing_status)}`}
                    >
                      {cv.processing_status === "processing" && (
                        <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-sky-400" />
                      )}
                      {cv.processing_status ?? "pending"}
                    </span>

                    <button
                      type="button"
                      onClick={() => void download(cv.public_id)}
                      className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:bg-slate-800"
                    >
                      Download
                    </button>

                    {cv.processing_status === "failed" && (
                      <button
                        type="button"
                        onClick={() => void retry(cv.public_id)}
                        className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-1.5 text-xs font-medium text-amber-200 transition hover:bg-amber-500/20"
                      >
                        Try Again
                      </button>
                    )}

                    <button
                      type="button"
                      onClick={() => void remove(cv.public_id)}
                      className="rounded-lg border border-red-500/30 bg-red-950/40 px-3 py-1.5 text-xs font-medium text-red-200 transition hover:bg-red-950"
                    >
                      Delete
                    </button>
                  </div>
                </div>

                {cv.processing_status === "failed" && cv.processing_error && (
                  <p className="mt-3 rounded-lg border border-rose-500/20 bg-rose-950/30 px-3 py-2 text-xs text-rose-200">
                    {cv.processing_error}
                  </p>
                )}

                {analysis && (
                  <div className={`mt-3 rounded-lg border p-3.5 text-sm ${tone.bg}`}>
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className={`text-base font-bold ${tone.text}`}>
                          {score}/100
                        </span>
                        <span className="text-xs font-medium text-slate-300">
                          AI-assisted match score
                        </span>
                      </div>
                      <span className="rounded-full border border-slate-700/80 bg-slate-900/70 px-2 py-0.5 text-[11px] text-slate-400">
                        Suggestion only · Recruiter review required
                      </span>
                    </div>
                    <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
                      <div
                        className={`h-full rounded-full transition-all ${tone.bar}`}
                        style={{ width: `${Math.min(100, Math.max(0, score))}%` }}
                      />
                    </div>
                    <p className="mt-2.5 text-xs leading-relaxed text-slate-300">
                      {analysis.explanation ?? "No explanation available."}
                    </p>
                  </div>
                )}

                {cv.processing_status === "processed" && missingAnalyses[cv.public_id] && (
                  <p className="mt-3 text-xs text-slate-500">
                    Processed before AI scoring was enabled — re-upload to analyze with Groq.
                  </p>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
