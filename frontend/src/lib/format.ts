import type { CreditTxn, EngineName } from "@/lib/types";

export const ENGINE_LABELS: Record<EngineName, string> = {
  google: "Google",
  indexnow: "Bing / Yandex",
};

export const REASON_LABELS: Record<CreditTxn["reason"], string> = {
  signup_bonus: "Signup bonus",
  submission: "URL submission",
  refund: "Refund",
  admin_adjust: "Admin adjustment",
  ai_audit: "AI page check",
};

export const formatDate = (iso: string) =>
  new Date(iso).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });

/** "just now", "5 min ago", "3 h ago", "2 days ago" (falls back to the date after a week). */
export function timeAgo(iso: string): string {
  const s = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000);
  if (s < 45) return "just now";
  if (s < 3600) return `${Math.round(s / 60)} min ago`;
  if (s < 86400) return `${Math.round(s / 3600)} h ago`;
  if (s < 7 * 86400) {
    const d = Math.round(s / 86400);
    return `${d} day${d === 1 ? "" : "s"} ago`;
  }
  return formatDate(iso);
}
