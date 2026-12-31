const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export type Requirement = {
  requirement_text: string;
  requirement_type: string;
  importance: "mandatory" | "preferred";
};

export type Criteria = {
  minimum_years_experience: number;
  required_skills: string[];
  preferred_skills: string[];
  education: string | null;
  not_required: string[];
  other_requirements: Requirement[];
};

export type JobCriteria = {
  public_id: string;
  version: number;
  criteria: Criteria;
  is_active: boolean;
  requirements: Array<Requirement & { public_id: string }>;
};

export type Job = {
  public_id: string;
  title: string;
  description: string | null;
  status: string;
  created_at: string;
  updated_at: string;
  criteria: JobCriteria | null;
};

export type LoginResult = {
  access_token: string;
  token_type: string;
};

export type CvFile = {
  public_id: string;
  original_filename: string;
  mime_type: string;
  size_bytes: number;
  source: string;
  created_at: string;
  processing_status: "pending" | "processing" | "processed" | "failed" | null;
  processing_error: string | null;
  processing_started_at: string | null;
  heartbeat_at: string | null;
};

export type CvAnalysis = {
  public_id: string;
  score: number | null;
  structured_output: Record<string, unknown>;
  explanation: string | null;
};

export type RequirementResult = {
  requirement_text: string;
  importance: string;
  status: "matched" | "partial" | "missing";
  evidence: string;
  reasoning: string;
  score: number;
};

export type RankedCandidate = {
  analysis_public_id: string;
  cv_public_id: string;
  original_filename: string;
  source: string;
  candidate_name: string | null;
  candidate_email: string | null;
  candidate_phone: string | null;
  extracted_data: Record<string, unknown>;
  score: number;
  explanation: string | null;
  requirement_results: RequirementResult[];
  score_breakdown: Record<string, unknown>;
  analyzed_at: string;
};

export type DashboardCvItem = {
  cv_public_id: string;
  original_filename: string;
  mime_type: string;
  size_bytes: number;
  source: string;
  created_at: string;
  processing_status: "pending" | "processing" | "processed" | "failed" | null;
  processing_error: string | null;
  candidate_name: string | null;
  match_score: number | null;
  sender_email: string | null;
  email_subject: string | null;
  email_received_at: string | null;
  gmail_message_id: string | null;
};

export type GmailAccount = {
  public_id: string;
  email_address: string;
  status: string;
  default_job_id: number | null;
  default_job_public_id: string | null;
  created_at: string;
};

export type GmailSyncResult = {
  emails_checked: number;
  queued: number;
  skipped_duplicates: number;
  skipped_invalid: number;
};

async function request<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null,
): Promise<T> {
  const headers = new Headers(options.headers);
  headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);

  const response = await fetch(`${API_URL}${path}`, { ...options, headers });
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      message = body.detail ?? message;
    } catch {
      message = response.statusText || message;
    }
    throw new Error(message);
  }

  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

async function uploadRequest<T>(
  path: string,
  formData: FormData,
  token: string,
): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
    body: formData,
  });
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      message = body.detail ?? message;
    } catch {
      message = response.statusText || message;
    }
    throw new Error(message);
  }
  return response.json() as Promise<T>;
}

export const api = {
  register(email: string, displayName: string, password: string) {
    return request("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, display_name: displayName, password }),
    });
  },
  login(email: string, password: string) {
    return request<LoginResult>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
  },
  me(token: string) {
    return request("/api/v1/auth/me", {}, token);
  },
  listJobs(token: string) {
    return request<Job[]>("/api/v1/jobs", {}, token);
  },
  createJob(token: string, title: string, description: string | null, criteria: Criteria) {
    return request<Job>(
      "/api/v1/jobs",
      {
        method: "POST",
        body: JSON.stringify({ title, description, criteria }),
      },
      token,
    );
  },
  updateJob(
    token: string,
    publicId: string,
    title: string,
    description: string | null,
    criteria: Criteria,
  ) {
    return request<Job>(
      `/api/v1/jobs/${publicId}`,
      {
        method: "PATCH",
        body: JSON.stringify({ title, description, criteria }),
      },
      token,
    );
  },
  deleteJob(token: string, publicId: string) {
    return request<void>(`/api/v1/jobs/${publicId}`, { method: "DELETE" }, token);
  },
  uploadCvs(token: string, files: File[], jobId: string) {
    const formData = new FormData();
    files.forEach((file) => formData.append("files", file));
    formData.append("job_id", jobId);
    return uploadRequest<CvFile[]>("/api/v1/cvs/upload", formData, token);
  },
  listCvs(token: string) {
    return request<CvFile[]>("/api/v1/cvs", {}, token);
  },
  getCvDownloadUrl(token: string, publicId: string) {
    return request<{ download_url: string }>(
      `/api/v1/cvs/${publicId}/download`,
      {},
      token,
    );
  },
  retryCv(token: string, publicId: string) {
    return request<CvFile>(
      `/api/v1/cvs/${publicId}/retry`,
      { method: "POST" },
      token,
    );
  },
  getCvAnalysis(token: string, publicId: string) {
    return request<CvAnalysis>(
      `/api/v1/cvs/${publicId}/analysis`,
      {},
      token,
    );
  },
  deleteCv(token: string, publicId: string) {
    return request<void>(`/api/v1/cvs/${publicId}`, { method: "DELETE" }, token);
  },
  listRankings(token: string, jobId: string) {
    return request<RankedCandidate[]>(`/api/v1/jobs/${jobId}/rankings`, {}, token);
  },
  listDashboardCvs(token: string) {
    return request<DashboardCvItem[]>("/api/v1/cvs/dashboard", {}, token);
  },
  connectGmail(token: string) {
    return request<{ authorization_url: string }>("/api/v1/gmail/connect", {}, token);
  },
  listGmailAccounts(token: string) {
    return request<GmailAccount[]>("/api/v1/gmail/accounts", {}, token);
  },
  setGmailDefaultJob(token: string, accountPublicId: string, jobPublicId: string) {
    return request<GmailAccount>(
      `/api/v1/gmail/accounts/${accountPublicId}/default-job`,
      {
        method: "PATCH",
        body: JSON.stringify({ job_public_id: jobPublicId }),
      },
      token,
    );
  },
  syncGmail(token: string, accountPublicId: string) {
    return request<GmailSyncResult>(
      `/api/v1/gmail/accounts/${accountPublicId}/sync`,
      { method: "POST" },
      token,
    );
  },
  disconnectGmail(token: string, accountPublicId: string) {
    return request<void>(`/api/v1/gmail/accounts/${accountPublicId}`, { method: "DELETE" }, token);
  },
};
