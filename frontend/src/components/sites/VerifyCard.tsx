"use client";

import { CheckCircle2, RefreshCw } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import StatusBadge from "@/components/sites/StatusBadge";
import Button from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import ErrorText from "@/components/ui/ErrorText";
import { formatDate } from "@/lib/format";

type Props = {
  title: string;
  subtitle: string;
  badge: string;
  verified: boolean;
  verifiedAt: string | null;
  checkedAt: string | null;
  error: string | null;
  disabled?: boolean;
  onVerify: () => Promise<void>;
  children: React.ReactNode;
};

export default function VerifyCard(p: Props) {
  const [busy, setBusy] = useState(false);
  const [requestError, setRequestError] = useState<string | null>(null);

  async function verify() {
    setBusy(true);
    setRequestError(null);
    try {
      await p.onVerify();
      toast.success(`${p.badge} status checked`);
    } catch (err) {
      setRequestError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card>
      <CardHeader className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <CardTitle>{p.title}</CardTitle>
          <CardDescription>{p.subtitle}</CardDescription>
        </div>
        <StatusBadge ok={p.verified} label={p.badge} />
      </CardHeader>

      <CardContent className="space-y-4">
        <div className="space-y-3 text-sm leading-relaxed text-slate-600">{p.children}</div>

        <div className="flex flex-wrap items-center gap-3 border-t border-slate-100 pt-4">
          <Button onClick={verify} loading={busy} disabled={busy || p.disabled}>
            <RefreshCw className="h-3.5 w-3.5" />
            {busy ? "Checking…" : p.verified ? "Re-check" : "Verify now"}
          </Button>
          {p.verified && p.verifiedAt && (
            <span className="inline-flex items-center gap-1.5 text-xs font-medium text-emerald-700">
              <CheckCircle2 className="h-3.5 w-3.5" />
              Verified {formatDate(p.verifiedAt)}
            </span>
          )}
          {!p.verified && p.checkedAt && (
            <span className="text-xs text-slate-500">Last checked {formatDate(p.checkedAt)}</span>
          )}
        </div>

        {!p.verified && p.error && <ErrorText message={p.error} />}
        <ErrorText message={requestError} />
      </CardContent>
    </Card>
  );
}
