import { useEffect, useState, type ChangeEvent } from "react";

import { api, type CvFile } from "../api/client";

type CvManagerProps = {
  token: string;
};

export function CvManager({ token }: CvManagerProps) {
  const [files, setFiles] = useState<File[]>([]);
  const [uploaded, setUploaded] = useState<CvFile[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    void api.listCvs(token)
      .then(setUploaded)
      .catch((err) => setError(err instanceof Error ? err.message : "Unable to load CVs"));
  }, [token]);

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

  function selectFiles(event: ChangeEvent<HTMLInputElement>) {
    setFiles(Array.from(event.target.files ?? []));
  }

  async function upload() {
    if (files.length === 0) return;
    setBusy(true);
    setError("");
    try {
      const result = await api.uploadCvs(token, files);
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

  async function retry(publicId: string) {
    setError("");
    try {
      const refreshed = await api.retryCv(token, publicId);
      setUploaded((current) =>
        current.map((cv) => (cv.public_id === publicId ? refreshed : cv)),
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to retry CV");
    }
  }

  return (
    <section className="mt-8 rounded-xl border border-slate-700 bg-slate-900 p-6">
      <h2 className="text-xl font-semibold">CV files</h2>
      <p className="mt-1 text-sm text-slate-400">Upload one or more PDF or DOCX CVs.</p>

      <div className="mt-4 flex flex-wrap items-center gap-3">
        <input
          type="file"
          accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
          multiple
          onChange={selectFiles}
          className="block max-w-full text-sm text-slate-300"
        />
        <button
          type="button"
          onClick={() => void upload()}
          disabled={busy || files.length === 0}
          className="rounded-md bg-cyan-500 px-4 py-2 font-semibold text-slate-950 disabled:opacity-50"
        >
          {busy ? "Uploading..." : "Upload CVs"}
        </button>
      </div>

      {error && <p className="mt-4 rounded-md bg-red-950 p-3 text-red-200">{error}</p>}

      {uploaded.length > 0 && (
        <ul className="mt-5 grid gap-3">
          {uploaded.map((cv) => (
            <li key={cv.public_id} className="flex items-center justify-between gap-4 rounded-md border border-slate-700 p-3">
              <div className="min-w-0">
                <p className="truncate font-medium">{cv.original_filename}</p>
                <p className="text-xs text-slate-400">{Math.ceil(cv.size_bytes / 1024)} KB</p>
              </div>
              <button
                type="button"
                onClick={() => void download(cv.public_id)}
                className="rounded-md border border-slate-700 px-3 py-2 text-sm"
              >
                Download
              </button>
              <span className="rounded-full border border-slate-600 px-2 py-1 text-xs">
                {cv.processing_status ?? "pending"}
              </span>
              {cv.processing_status === "failed" && (
                <button
                  type="button"
                  onClick={() => void retry(cv.public_id)}
                  className="rounded-md border border-amber-700 px-3 py-2 text-sm text-amber-200"
                >
                  Try Again
                </button>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
