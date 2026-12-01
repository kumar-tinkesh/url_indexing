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
