"use client";

import { Lock } from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";

import Button from "@/components/ui/Button";
import ErrorText from "@/components/ui/ErrorText";
import Input from "@/components/ui/Input";
import { resetPassword } from "@/lib/api";
import { useAuth } from "@/lib/auth";

function ResetForm() {
  const token = useSearchParams().get("token") ?? "";
  const router = useRouter();
  const { setUser } = useAuth();
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (password !== confirm) {
      setError("Passwords don't match");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      setUser((await resetPassword(token, password)).user);
      router.replace("/dashboard");
    } catch (err) {
      setError((err as Error).message);
      setBusy(false);
    }
  }

  if (!token) return <ErrorText message="This reset link is incomplete. Request a new one." />;

  return (
    <form onSubmit={onSubmit} className="space-y-4">
      <Input
        label="New password"
        type="password"
        placeholder="Min 8 characters"
        icon={<Lock className="h-4 w-4" />}
        required
        minLength={8}
        maxLength={72}
        value={password}
        onChange={(e) => setPassword(e.target.value)}
      />
      <Input
        label="Repeat new password"
        type="password"
        placeholder="Repeat password"
        icon={<Lock className="h-4 w-4" />}
        required
        value={confirm}
        onChange={(e) => setConfirm(e.target.value)}
      />
      <ErrorText message={error} />
      <Button type="submit" loading={busy} size="lg" className="w-full">
        {busy ? "Saving…" : "Set new password"}
      </Button>
    </form>
  );
}

export default function ResetPasswordPage() {
  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-bold tracking-tight text-slate-900">Set a new password</h1>
        <p className="mt-1 text-sm text-slate-500">Choose a strong password for your account.</p>
      </div>
      <Suspense>
        <ResetForm />
      </Suspense>
      <p className="text-center text-sm text-slate-500">
        <Link href="/forgot-password" className="font-medium text-indigo-600 hover:underline">
          Request a new link
        </Link>
      </p>
    </div>
  );
}
