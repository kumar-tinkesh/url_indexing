// Mirrors backend response schemas.

export type User = {
  id: number;
  email: string;
  full_name: string | null;
  role: "admin" | "user";
  is_active: boolean;
  email_verified: boolean;
  email_notifications: boolean;
  credits: number;
  permissions: Record<string, boolean>;
  max_batch_size: number;
  created_at: string;
};

export type AuthResponse = { user: User };

export type CreditTxn = {
  id: number;
  amount: number;
  balance_after: number;
  reason: "signup_bonus" | "submission" | "refund" | "admin_adjust" | "ai_audit";
  note: string | null;
  created_by_id: number | null;
  submission_id: number | null;
  created_at: string;
};

export type Page<T> = { items: T[]; total: number; limit: number; offset: number };

export type CreditAction = "add" | "remove" | "set";

export type Site = {
  id: number;
  domain: string;
  created_at: string;
  google_sa_email: string | null;
  google_property: string | null;
  google_verified: boolean;
  google_verified_at: string | null;
  google_checked_at: string | null;
  google_error: string | null;
  indexnow_key: string | null;
  indexnow_key_url: string | null;
  indexnow_verified: boolean;
  indexnow_verified_at: string | null;
  indexnow_checked_at: string | null;
  indexnow_error: string | null;
};

export type ServiceAccountInfo = { email: string; file: string; sites: number };

export type EngineName = "google" | "indexnow";

export type EngineInfo = { name: EngineName; label: string; cost_per_url: number; allowed: boolean };

export type Submission = {
  id: number;
  engine: EngineName;
  status: "queued" | "processing" | "done" | "failed";
  site_id: number | null;
  total_urls: number;
  submitted_count: number;
  failed_count: number;
  indexed_count: number;
  credits_used: number;
  credits_refunded: number;
  created_at: string;
  updated_at: string;
};

export type UrlItem = {
  id: number;
  url: string;
  submit_status: "pending" | "submitted" | "failed";
  submit_error: string | null;
  submitted_at: string | null;
  index_status: "unknown" | "indexed" | "not_indexed";
  index_source: string | null;
  index_detail: string | null;
  last_crawl_at: string | null;
  last_checked_at: string | null;
  next_check_at: string | null;
  check_count: number;
};

export type IndexCheckStatus = { serper_enabled: boolean; allowed: boolean; days: number[] };

export type Sitemap = {
  path: string;
  last_submitted: string | null;
  last_downloaded: string | null;
  is_pending: boolean;
  is_index: boolean;
  warnings: number;
  errors: number;
  urls_submitted: number | null;
};

export type IndexChecker = "gsc" | "gsc_oauth" | "serper" | "mixed" | null;

export type SubmissionDetail = Submission & { urls: UrlItem[]; index_checker: IndexChecker };

export type RejectedUrl = { url: string; reason: string };

export type SubmissionCreated = { submission: Submission; rejected: RejectedUrl[] };

export type Stats = { total_urls: number; submitted: number; failed: number; indexed: number };

export type PermissionInfo = { key: string; label: string; description: string };

export type UserActivity = {
  sites: number;
  google_verified_sites: number;
  submissions: number;
  urls_submitted: number;
  urls_failed: number;
  urls_indexed: number;
};

export type AdminUserDetail = { user: User; activity: UserActivity };

export type AuditLog = {
  id: number;
  admin_id: number | null;
  admin_email: string | null;
  action: string;
  changes: Record<string, [unknown, unknown]>;
  created_at: string;
};

export type AdminUserUpdate = Partial<{
  is_active: boolean;
  role: "admin" | "user";
  permissions: Record<string, boolean>;
  max_batch_size: number;
  email_verified: boolean;
}>;

export type ApiKey = {
  id: number;
  name: string;
  key_prefix: string;
  revoked: boolean;
  last_used_at: string | null;
  created_at: string;
};

export type ApiKeyCreated = ApiKey & { key: string };

export type AiStatus = {
  enabled: boolean;
  provider: string | null;
  cost_per_check: number;
  allowed: boolean;
  cache_hours: number;
};

export type AuditIssue = { severity: "high" | "medium" | "low"; title: string; evidence: string; fix: string };

export type PageAudit = {
  id: number;
  url: string;
  url_item_id: number | null;
  facts: Record<string, unknown>;
  google: Record<string, unknown> | null;
  analysis: {
    verdict: "ok" | "warning" | "problem";
    summary: string;
    issues: AuditIssue[];
    next_steps: string[];
  };
  source: "llm" | "rules";
  credits_charged: number;
  created_at: string;
  cached: boolean;
};

export type GscStatus = {
  configured: boolean;
  allowed: boolean;
  connected: boolean;
  google_email: string | null;
  connected_at: string | null;
  last_error: string | null;
};

export type GscProperty = { site_url: string; permission: string };

export type AdminOverview = {
  users_total: number;
  users_active: number;
  users_blocked: number;
  users_unverified: number;
  signups_7d: number;
  submissions_today: number;
  submissions_7d: number;
  urls_submitted_7d: number;
  urls_failed_7d: number;
  urls_indexed_total: number;
  urls_submitted_total: number;
  credits_outstanding: number;
  ai_checks_today: number;
  google_accounts: { email: string; sites: number; used_today: number; limit: number }[];
  recent_signups: { id: number; email: string; created_at: string; email_verified: boolean }[];
};

// --- activity timeline ---

export type EventLevel = "success" | "info" | "warning" | "error" | "action";

export type ActivityEvent = {
  id: number;
  site_id: number | null;
  url: string | null;
  url_item_id: number | null;
  kind: string;
  level: EventLevel;
  message: string;
  ref_url: string | null;
  ref_label: string | null;
  data: Record<string, unknown> | null;
  created_at: string;
};

export type EventPage = { items: ActivityEvent[]; total: number; next_before_id: number | null };

export type UrlSubmission = {
  url_item_id: number;
  submission_id: number;
  engine: EngineName;
  submit_status: UrlItem["submit_status"];
  submit_error: string | null;
  submitted_at: string | null;
  index_status: UrlItem["index_status"];
  index_detail: string | null;
  last_checked_at: string | null;
  next_check_at: string | null;
};

export type UrlDetail = {
  url: string;
  site_id: number | null;
  site_domain: string | null;
  index_status: UrlItem["index_status"];
  tracked: {
    lastmod: string | null;
    first_seen_at: string;
    last_seen_at: string;
    in_sitemap: boolean;
    pending_submit: boolean;
    last_submitted_at: string | null;
  } | null;
  submissions: UrlSubmission[];
  links: { page: string; gsc_inspect: string; google_search: string; bing_search: string };
  events: ActivityEvent[];
};

// --- auto-indexing ---

export type AutoIndex = {
  enabled: boolean;
  sitemap_url: string;
  indexnow: boolean;
  gsc_sitemap: boolean;
  skip_existing: boolean;
  hook_url: string | null;
  sync_every_hours: number;
  last_synced_at: string | null;
  last_sync_error: string | null;
  last_sync_found: number | null;
  last_sync_new: number | null;
  tracked: number;
  in_sitemap: number;
  pending: number;
  submitted: number;
  indexnow_ready: boolean;
  google_ready: boolean;
};

export type AutoIndexIn = {
  enabled: boolean;
  sitemap_url: string | null;
  indexnow: boolean;
  gsc_sitemap: boolean;
  skip_existing: boolean;
};

export type TrackedUrl = {
  url: string;
  lastmod: string | null;
  first_seen_at: string;
  in_sitemap: boolean;
  pending_submit: boolean;
  last_submitted_at: string | null;
  index_status: UrlItem["index_status"];
  index_detail: string | null;
};
