import { useEffect, useMemo, useState } from "react";

import {
  api,
  type DashboardCvItem,
  type GmailAccount,
  type Job,
} from "../api/client";

type Props = {
  token: string;
  jobsVersion?: number;
};

type StatusFilter = "all" | "pending" | "processing" | "processed" | "failed";

function statusBadge(status: DashboardCvItem["processing_status"]) {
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

function sourceBadge(source: string) {
  return source === "gmail"
    ? "border-violet-500/30 bg-violet-500/10 text-violet-300"
    : "border-cyan-500/30 bg-cyan-500/10 text-cyan-300";
}

export function EmailCvDashboard({ token, jobsVersion = 0 }: Props) {
  const [items, setItems] = useState<DashboardCvItem[]>([]);
  const [accounts, setAccounts] = useState<GmailAccount[]>([]);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [filter, setFilter] = useState<StatusFilter>("all");
  const [loading, setLoading] = useState(false);
  const [syncingId, setSyncingId] = useState<string | null>(null);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  async function loadAll() {
    setLoading(true);
    setError("");
    try {
      const [dashboardItems, gmailAccounts, jobList] = await Promise.all([
        api.listDashboardCvs(token),
        api.listGmailAccounts(token),
        api.listJobs(token),
      ]);
      setItems(dashboardItems);
      setAccounts(gmailAccounts);
      setJobs(jobList);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load email & CV dashboard");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadAll();
  }, [token, jobsVersion]);

  useEffect(() => {
    const hasActive = items.some(
      (item) => item.processing_status === "pending" || item.processing_status === "processing",
    );
    if (!hasActive) return;
    const timer = window.setInterval(() => {
      void api.listDashboardCvs(token).then(setItems).catch(() => undefined);
    }, 3000);
    return () => window.clearInterval(timer);
  }, [items, token]);

  const counts = useMemo(() => {
    const result: Record<StatusFilter, number> = {
      all: items.length,
      pending: 0,
      processing: 0,
      processed: 0,
      failed: 0,
    };
    for (const item of items) {
      const st = item.processing_status ?? "pending";
      if (st in result) result[st as StatusFilter] += 1;
    }
    return result;
  }, [items]);

  const filtered = useMemo(() => {
    if (filter === "all") return items;
    return items.filter((item) => (item.processing_status ?? "pending") === filter);
  }, [items, filter]);

  async function connectGmail() {
    setError("");
    setNotice("");
    try {
      const { authorization_url } = await api.connectGmail(token);
      window.open(authorization_url, "_blank", "noopener,noreferrer");
      setNotice("Opened Google consent screen in a new tab. After approving, click Refresh.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to start Gmail connection");
    }
  }

  async function updateDefaultJob(accountId: string, jobPublicId: string) {
    if (!jobPublicId) return;
    setError("");
    setNotice("");
    try {
      const updated = await api.setGmailDefaultJob(token, accountId, jobPublicId);
      setAccounts((current) =>
        current.map((acc) => (acc.public_id === accountId ? updated : acc)),
      );
      setNotice("Default job updated for incoming Gmail CVs.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to set default job");
    }
  }

  async function syncNow(accountId: string) {
    setSyncingId(accountId);
    setError("");
    setNotice("");
    try {
      const stats = await api.syncGmail(token, accountId);
      setNotice(
        `Sync complete: checked ${stats.emails_checked} email(s), queued ${stats.queued} new CV(s), skipped ${stats.skipped_duplicates} duplicate(s).`,
      );
      setItems(await api.listDashboardCvs(token));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gmail sync failed");
    } finally {
      setSyncingId(null);
    }
  }

  async function disconnect(accountId: string) {
    setError("");
    setNotice("");
    try {
      await api.disconnectGmail(token, accountId);
      setAccounts((current) => current.filter((acc) => acc.public_id !== accountId));
      setNotice("Gmail account disconnected.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to disconnect Gmail");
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

  async function deleteCv(cvPublicId: string) {
    setError("");
    try {
      await api.deleteCv(token, cvPublicId);
      setItems((current) => current.filter((item) => item.cv_public_id !== cvPublicId));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to delete CV");
    }
  }

  return (
    <div className="space-y-6">
      {/* Gmail Connection Card */}
      <section className="rounded-xl border border-slate-800 bg-slate-900/70 p-6 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-widest text-violet-400">
              Gmail Automation
            </p>
            <h2 className="mt-1 text-xl font-bold text-white">Connected Gmail Inbox</h2>
            <p className="mt-1 text-sm text-slate-400">
              Polls every 5 minutes in the background for new PDF/DOCX CV attachments (read-only).
            </p>
          </div>
          <div className="flex flex-wrap gap-2.5">
            <button
              type="button"
              onClick={() => void loadAll()}
              disabled={loading}
              className="rounded-lg border border-slate-700 bg-slate-800 px-3.5 py-2 text-sm font-medium text-slate-200 transition hover:bg-slate-700 disabled:opacity-45"
            >
              {loading ? "Refreshing..." : "Refresh"}
            </button>
            <button
              type="button"
              onClick={() => void connectGmail()}
              className="rounded-lg bg-violet-500 px-4 py-2 text-sm font-semibold text-white shadow-sm shadow-violet-500/20 transition hover:bg-violet-400"
            >
              + Connect Gmail
            </button>
          </div>
        </div>

        {notice && (
          <p className="mt-4 rounded-lg border border-emerald-500/30 bg-emerald-950/50 px-4 py-2.5 text-sm text-emerald-200">
            {notice}
          </p>
        )}
        {error && (
          <p className="mt-4 rounded-lg border border-red-500/30 bg-red-950/60 px-4 py-2.5 text-sm text-red-200">
            {error}
          </p>
        )}

        {accounts.length === 0 ? (
          <div className="mt-4 rounded-lg border border-dashed border-slate-700 bg-slate-950/40 p-5 text-sm text-slate-400">
            No Gmail account connected yet. Click <span className="text-slate-200">+ Connect Gmail</span> to authorize read-only access.
          </div>
        ) : (
          <ul className="mt-4 grid gap-3">
            {accounts.map((acc) => (
              <li
                key={acc.public_id}
                className="flex flex-wrap items-center justify-between gap-4 rounded-lg border border-slate-800 bg-slate-950/60 p-4"
              >
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="truncate font-semibold text-white">{acc.email_address}</p>
                    <span
                      className={`rounded-full border px-2 py-0.5 text-[11px] font-medium capitalize ${
                        acc.status === "active"
                          ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
                          : "border-rose-500/30 bg-rose-500/10 text-rose-300"
                      }`}
                    >
                      {acc.status}
                    </span>
                  </div>
                  <p className="mt-0.5 text-xs text-slate-500">
                    Connected {new Date(acc.created_at).toLocaleString()}
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-2.5">
                  <select
                    value={acc.default_job_public_id ?? ""}
                    onChange={(event) => void updateDefaultJob(acc.public_id, event.target.value)}
                    aria-label="Default job for Gmail CVs"
                    className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs text-slate-100 outline-none focus:border-cyan-500"
                  >
                    <option value="">Default job (newest)</option>
                    {jobs.map((job) => (
                      <option key={job.public_id} value={job.public_id}>
                        {job.title}
                      </option>
                    ))}
                  </select>

                  <button
                    type="button"
                    onClick={() => void syncNow(acc.public_id)}
                    disabled={syncingId === acc.public_id}
                    className="rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-3 py-1.5 text-xs font-medium text-cyan-200 transition hover:bg-cyan-500/20 disabled:opacity-45"
                  >
                    {syncingId === acc.public_id ? "Syncing..." : "Sync Now"}
                  </button>

                  <button
                    type="button"
                    onClick={() => void disconnect(acc.public_id)}
                    className="rounded-lg border border-red-500/30 bg-red-950/40 px-3 py-1.5 text-xs font-medium text-red-200 transition hover:bg-red-950"
                  >
                    Disconnect
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      {/* Unified Email & CV Table */}
      <section className="rounded-xl border border-slate-800 bg-slate-900/70 p-6 shadow-sm">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-widest text-cyan-400">
              All Sources
            </p>
            <h2 className="mt-1 text-2xl font-bold text-white">Email & CV Management</h2>
            <p className="mt-1 text-sm text-slate-400">
              Manual uploads and Gmail-received CVs in one unified view.
            </p>
          </div>
        </div>

        <div className="mt-5 flex flex-wrap gap-2 border-b border-slate-800 pb-4">
          {(["all", "pending", "processing", "processed", "failed"] as StatusFilter[]).map((key) => {
            const active = filter === key;
            return (
              <button
                key={key}
                type="button"
                onClick={() => setFilter(key)}
                className={`rounded-full border px-3 py-1 text-xs font-medium capitalize transition ${
                  active
                    ? "border-cyan-500/40 bg-cyan-500/15 text-cyan-200"
                    : "border-slate-700 bg-slate-950/60 text-slate-400 hover:text-slate-200"
                }`}
              >
                {key} ({counts[key]})
              </button>
            );
          })}
        </div>

        {loading && items.length === 0 ? (
          <div className="mt-6 rounded-xl border border-slate-800 bg-slate-950/30 p-10 text-center text-sm text-slate-400">
            Loading CVs...
          </div>
        ) : filtered.length === 0 ? (
          <div className="mt-6 rounded-xl border border-dashed border-slate-700 bg-slate-950/30 p-10 text-center text-sm text-slate-400">
            No CVs match the <span className="capitalize text-slate-200">{filter}</span> filter.
          </div>
        ) : (
          <div className="mt-5 overflow-x-auto">
            <table className="w-full min-w-[820px] border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-slate-800 text-xs font-semibold uppercase tracking-wider text-slate-500">
                  <th className="pb-3 pr-4">Candidate / File</th>
                  <th className="pb-3 pr-4">Source</th>
                  <th className="pb-3 pr-4">Email Details</th>
                  <th className="pb-3 pr-4">Status</th>
                  <th className="pb-3 pr-4">AI Score</th>
                  <th className="pb-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/80">
                {filtered.map((item) => (
                  <tr key={item.cv_public_id} className="align-top transition hover:bg-slate-950/40">
                    <td className="py-3.5 pr-4">
                      <p className="font-medium text-slate-100">
                        {item.candidate_name || "Name not extracted"}
                      </p>
                      <p className="mt-0.5 text-xs text-slate-400">{item.original_filename}</p>
                      <p className="mt-0.5 text-[11px] text-slate-500">
                        {Math.ceil(item.size_bytes / 1024)} KB · Added{" "}
                        {new Date(item.created_at).toLocaleDateString()}
                      </p>
                    </td>
                    <td className="py-3.5 pr-4">
                      <span
                        className={`inline-flex rounded-full border px-2 py-0.5 text-[11px] font-medium uppercase ${sourceBadge(item.source)}`}
                      >
                        {item.source}
                      </span>
                    </td>
                    <td className="py-3.5 pr-4 text-xs">
                      {item.source === "gmail" ? (
                        <div className="space-y-0.5">
                          <p className="text-slate-200">{item.sender_email || "Unknown sender"}</p>
                          <p className="max-w-[240px] truncate text-slate-400">
                            {item.email_subject || "(No subject)"}
                          </p>
                          <p className="text-[11px] text-slate-500">
                            {item.email_received_at
                              ? new Date(item.email_received_at).toLocaleString()
                              : "Unknown date"}
                            {item.gmail_message_id ? ` · Ref: ${item.gmail_message_id.slice(0, 10)}` : ""}
                          </p>
                        </div>
                      ) : (
                        <span className="text-slate-500">Manual upload</span>
                      )}
                    </td>
                    <td className="py-3.5 pr-4">
                      <span
                        className={`inline-flex rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize ${statusBadge(item.processing_status)}`}
                      >
                        {item.processing_status ?? "pending"}
                      </span>
                    </td>
                    <td className="py-3.5 pr-4 font-semibold">
                      {item.match_score !== null ? (
                        <span className="text-cyan-300">{item.match_score.toFixed(0)}/100</span>
                      ) : (
                        <span className="text-xs font-normal text-slate-500">—</span>
                      )}
                    </td>
                    <td className="py-3.5 text-right">
                      <div className="inline-flex gap-2">
                        <button
                          type="button"
                          onClick={() => void downloadCv(item.cv_public_id)}
                          className="rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1 text-xs font-medium text-slate-200 transition hover:bg-slate-800"
                        >
                          Download
                        </button>
                        <button
                          type="button"
                          onClick={() => void deleteCv(item.cv_public_id)}
                          className="rounded-lg border border-red-500/30 bg-red-950/40 px-2.5 py-1 text-xs font-medium text-red-200 transition hover:bg-red-950"
                        >
                          Delete
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
