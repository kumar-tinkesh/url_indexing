"use client";

import { ArrowRight, CheckCircle2, Loader2 } from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useRef, useState } from "react";

import ErrorText from "@/components/ui/ErrorText";
import { verifyEmail } from "@/lib/api";
import { useAuth } from "@/lib/auth";

function Verify() {
  const token = useSearchParams().get("token") ?? "";
  const { user, refresh } = useAuth();
  const [state, setState] = useState<"working" | "done" | "error">("working");
  const [error, setError] = useState<string | null>(null);
  const started = useRef(false);

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    if (!token) {
      setState("error");
      setError("This link is incomplete.");
      return;
    }
    verifyEmail(token)
      .then(() => {
        setState("done");
        refresh();
      })
      .catch((e) => {
        setState("error");
        setError(e.message);
      });
  }, [token, refresh]);

  if (state === "working") {
    return (
      <div className="flex items-center gap-2.5 rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-600">
        <Loader2 className="h-4 w-4 animate-spin text-indigo-600" />
        <span>Confirming your email…</span>
      </div>
    );
  }

  if (state === "error") {
    return (
      <div className="space-y-4">
        <ErrorText message={error} />
        <p className="text-sm text-slate-600">
          Log in and click <strong className="font-semibold text-slate-900">Resend email</strong> in the
          banner to get a fresh link.
        </p>
        <Link
          href="/login"
          className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-indigo-700"
        >
          Go to log in
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <div className="flex items-start gap-3 rounded-xl border border-emerald-200 bg-emerald-50/90 p-4 text-sm text-emerald-900">
        <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-emerald-600" />
        <span>Email confirmed! Your free signup credits have been added to your account.</span>
      </div>
      <Link
        href={user ? "/dashboard" : "/login"}
        className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-medium text-white shadow-xs transition-colors hover:bg-indigo-700"
      >
        {user ? "Go to dashboard" : "Log in"}
        <ArrowRight className="h-4 w-4" />
      </Link>
    </div>
  );
}

export default function VerifyEmailPage() {
  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-bold tracking-tight text-slate-900">Confirm email</h1>
        <p className="mt-1 text-sm text-slate-500">Verifying your email address.</p>
      </div>
      <Suspense>
        <Verify />
      </Suspense>
    </div>
  );
}
