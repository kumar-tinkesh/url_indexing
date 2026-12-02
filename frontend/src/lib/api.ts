// Single place for all backend calls. Each feature adds its functions below.

import type {
  AdminUserDetail,
  AdminUserUpdate,
  AiStatus,
  ApiKey,
  ApiKeyCreated,
  AdminOverview,
  AuditLog,
  AuthResponse,
  AutoIndex,
  AutoIndexIn,
  CreditAction,
  CreditTxn,
  EngineInfo,
  EngineName,
  EventLevel,
  EventPage,
  GscProperty,
  GscStatus,
  IndexCheckStatus,
  Page,
  PageAudit,
  PermissionInfo,
  RejectedUrl,
  ServiceAccountInfo,
  Site,
  Sitemap,
  Stats,
  Submission,
  SubmissionCreated,
  SubmissionDetail,
  TrackedUrl,
  UrlDetail,
  User,
} from "@/lib/types";

export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

// Login lives in an httpOnly cookie set by the backend; JS never sees the token.

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
    public rejected: RejectedUrl[] = [], // per-URL reasons, from submission errors
  ) {
    super(message);
  }
}

function errorMessage(body: unknown, status: number): string {
  const detail = (body as { detail?: unknown })?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail[0]?.msg) return detail[0].msg; // validation error
  const msg = (detail as { message?: unknown })?.message;
  if (typeof msg === "string") return msg;
  return `Request failed (${status})`;
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}/api${path}`, {
    ...init,
    credentials: "include",
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  const body = await res.json().catch(() => null);
  if (!res.ok) {
    const rejected = (body as { detail?: { rejected?: RejectedUrl[] } })?.detail?.rejected ?? [];
    throw new ApiError(res.status, errorMessage(body, res.status), rejected);
  }
  return body as T;
}

const post = <T>(path: string, data: unknown) =>
  apiFetch<T>(path, { method: "POST", body: JSON.stringify(data) });

// --- system ---
export const getHealth = () => apiFetch<{ status: string; database: string }>("/health");

// --- auth / me ---
export const signup = (email: string, password: string, full_name?: string) =>
  post<AuthResponse>("/auth/signup", { email, password, full_name: full_name || null });
export const login = (email: string, password: string) =>
  post<AuthResponse>("/auth/login", { email, password });
export const logout = () => post<{ message: string }>("/auth/logout", {});
export const getMe = () => apiFetch<User>("/users/me");
export const verifyEmail = (token: string) => post<AuthResponse>("/auth/verify-email", { token });
export const resendVerification = () => post<{ message: string }>("/auth/resend-verification", {});
export const forgotPassword = (email: string) => post<{ message: string }>("/auth/forgot-password", { email });
export const resetPassword = (token: string, new_password: string) =>
  post<AuthResponse>("/auth/reset-password", { token, new_password });
export const updateProfile = (changes: { full_name?: string | null; email_notifications?: boolean }) =>
  apiFetch<User>("/users/me", { method: "PATCH", body: JSON.stringify(changes) });
export const changePassword = (current_password: string, new_password: string) =>
  post<User>("/users/me/password", { current_password, new_password });
export const deleteAccount = (password: string) =>
  apiFetch<null>("/users/me", { method: "DELETE", body: JSON.stringify({ password }) });

// --- credits ---
export const getMyTransactions = (limit = 20, offset = 0) =>
  apiFetch<Page<CreditTxn>>(`/credits/transactions?limit=${limit}&offset=${offset}`);

// --- admin ---
export const adminListUsers = (
  q = "",
  limit = 20,
  offset = 0,
  filters: { role?: string; active?: string } = {},
) => {
  const params = new URLSearchParams({ q, limit: String(limit), offset: String(offset) });
  if (filters.role) params.set("role", filters.role);
  if (filters.active) params.set("active", filters.active);
  return apiFetch<Page<User>>(`/admin/users?${params}`);
};
export const adminGetUser = (id: number) => apiFetch<AdminUserDetail>(`/admin/users/${id}`);
export const adminUpdateUser = (id: number, changes: AdminUserUpdate) =>
  apiFetch<User>(`/admin/users/${id}`, { method: "PATCH", body: JSON.stringify(changes) });
export const adminUserAudit = (id: number, limit = 20, offset = 0) =>
  apiFetch<Page<AuditLog>>(`/admin/users/${id}/audit?limit=${limit}&offset=${offset}`);
export const adminUserSubmissions = (id: number, limit = 10) =>
  apiFetch<Page<Submission>>(`/admin/users/${id}/submissions?limit=${limit}`);
export const adminPermissions = () => apiFetch<PermissionInfo[]>("/admin/permissions");
export const adminAdjustCredits = (
  userId: number,
  action: CreditAction,
  amount: number,
  note?: string,
) => post<User>(`/admin/users/${userId}/credits`, { action, amount, note: note || null });
export const adminUserTransactions = (userId: number, limit = 20, offset = 0) =>
  apiFetch<Page<CreditTxn>>(
    `/admin/users/${userId}/credits/transactions?limit=${limit}&offset=${offset}`,
  );

// --- sites ---
export const listSites = () => apiFetch<Site[]>("/sites");
export const getSite = (id: number) => apiFetch<Site>(`/sites/${id}`);
export const addSite = (domain: string) => post<Site>("/sites", { domain });
export const deleteSite = (id: number) => apiFetch<null>(`/sites/${id}`, { method: "DELETE" });
export const verifySite = (id: number, engine: "google" | "indexnow") =>
  post<Site>(`/sites/${id}/verify/${engine}`, {});

export const listSitemaps = (siteId: number) => apiFetch<Sitemap[]>(`/sites/${siteId}/sitemaps`);
export const submitSitemap = (siteId: number, url: string) =>
  post<Sitemap[]>(`/sites/${siteId}/sitemaps`, { url });

// --- auto-indexing (sitemap sync) ---
export const getAutoIndex = (siteId: number) => apiFetch<AutoIndex>(`/sites/${siteId}/autoindex`);
export const saveAutoIndex = (siteId: number, body: AutoIndexIn) =>
  apiFetch<AutoIndex>(`/sites/${siteId}/autoindex`, { method: "PUT", body: JSON.stringify(body) });
export const syncAutoIndex = (siteId: number) =>
  post<{ queued: boolean; message: string }>(`/sites/${siteId}/autoindex/sync`, {});
export const rotateSyncHook = (siteId: number) => post<AutoIndex>(`/sites/${siteId}/autoindex/rotate-hook`, {});
export const listTrackedUrls = (siteId: number, limit = 50, offset = 0) =>
  apiFetch<Page<TrackedUrl>>(`/sites/${siteId}/tracked-urls?limit=${limit}&offset=${offset}`);

// --- activity timeline ---
export const listActivity = (
  opts: { siteId?: number; siteOnly?: boolean; level?: EventLevel; beforeId?: number; limit?: number } = {},
) => {
  const params = new URLSearchParams({ limit: String(opts.limit ?? 30) });
  if (opts.siteId) params.set("site_id", String(opts.siteId));
  if (opts.siteOnly) params.set("site_only", "true");
  if (opts.level) params.set("level", opts.level);
  if (opts.beforeId) params.set("before_id", String(opts.beforeId));
  return apiFetch<EventPage>(`/activity?${params}`);
};
export const getUrlDetail = (url: string) =>
  apiFetch<UrlDetail>(`/activity/url?url=${encodeURIComponent(url)}`);
export const urlPageHref = (url: string) => `/url?u=${encodeURIComponent(url)}`;

// --- admin: google pool ---
export const adminServiceAccounts = () => apiFetch<ServiceAccountInfo[]>("/admin/service-accounts");

// --- submissions ---
export const getEngines = () => apiFetch<EngineInfo[]>("/submissions/engines");
export const getStats = () => apiFetch<Stats>("/submissions/stats");
export const createSubmission = (engine: EngineName, urls: string[]) =>
  post<SubmissionCreated>("/submissions", { engine, urls });
export const listSubmissions = (limit = 20, offset = 0) =>
  apiFetch<Page<Submission>>(`/submissions?limit=${limit}&offset=${offset}`);
export const getSubmission = (id: number) => apiFetch<SubmissionDetail>(`/submissions/${id}`);
export const getIndexCheckStatus = () => apiFetch<IndexCheckStatus>("/submissions/index-check-status");
export const recheckSubmission = (id: number) =>
  post<{ queued: number }>(`/submissions/${id}/recheck`, {});

// --- API keys ---
export const listApiKeys = () => apiFetch<ApiKey[]>("/apikeys");
export const createApiKey = (name: string) => post<ApiKeyCreated>("/apikeys", { name });
export const revokeApiKey = (id: number) => apiFetch<ApiKey>(`/apikeys/${id}`, { method: "DELETE" });

// --- AI ---
export const getAiStatus = () => apiFetch<AiStatus>("/ai/status");
export const aiPageCheck = (url: string) => post<PageAudit>("/ai/page-check", { url });
export const aiDiagnose = (urlItemId: number) => post<PageAudit>(`/ai/diagnose/${urlItemId}`, {});
export const listAiAudits = (limit = 20) => apiFetch<PageAudit[]>(`/ai/audits?limit=${limit}`);

// --- Search Console (OAuth) ---
export const getGscStatus = () => apiFetch<GscStatus>("/gsc/status");
export const gscConnect = () => post<{ auth_url: string }>("/gsc/connect", {});
export const gscProperties = (refresh = false) => apiFetch<GscProperty[]>(`/gsc/properties?refresh=${refresh}`);
export const gscDisconnect = () => apiFetch<null>("/gsc", { method: "DELETE" });

// --- admin extras ---
export const adminOverview = () => apiFetch<AdminOverview>("/admin/overview");
export const adminSendPasswordReset = (id: number) =>
  post<{ message: string }>(`/admin/users/${id}/send-password-reset`, {});

// --- downloads (plain links; the session cookie goes along) ---
export const submissionCsvUrl = (id: number) => `${API_URL}/api/submissions/${id}/export.csv`;
