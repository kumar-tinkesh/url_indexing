"use client";

import { CheckCircle2, MailWarning, Send } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { resendVerification } from "@/lib/api";
import { useAuth } from "@/lib/auth";

export default function VerifyBanner() {
  const { user } = useAuth();
  const [msg, setMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  if (!user || user.email_verified) return null;

  async function resend() {
    setBusy(true);
    try {
      const res = await resendVerification();
      setMsg(res.message);
      toast.success("Verification email sent");
    } catch (err) {
      const m = (err as Error).message;
      setMsg(m);
      toast.error(m);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mb-6 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-200 bg-amber-50/90 px-4 py-3 text-sm text-amber-950 shadow-2xs">
      <div className="flex items-center gap-2.5">
        <MailWarning className="h-4 w-4 shrink-0 text-amber-600" />
        <span>
          Confirm your email (<strong className="font-semibold">{user.email}</strong>) to unlock URL
          submissions and claim your free credits.
        </span>
      </div>
      {msg ? (
        <span className="inline-flex items-center gap-1.5 text-xs font-medium text-emerald-800">
          <CheckCircle2 className="h-3.5 w-3.5" />
          {msg}
        </span>
      ) : (
        <button
          onClick={resend}
          disabled={busy}
          className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-amber-300 bg-white px-3 py-1 text-xs font-semibold text-amber-900 shadow-2xs transition-colors hover:bg-amber-100/60 disabled:opacity-50"
        >
          <Send className="h-3 w-3" />
          {busy ? "Sending…" : "Resend email"}
        </button>
      )}
    </div>
  );
}
