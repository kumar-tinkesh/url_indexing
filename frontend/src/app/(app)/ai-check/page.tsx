"use client";

import { Globe, History, Loader2, ShieldAlert, Sparkles } from "lucide-react";
import { useEffect, useState } from "react";

import AuditResult from "@/components/ai/AuditResult";
import Badge, { type BadgeTone } from "@/components/ui/Badge";
import Button from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import ErrorText from "@/components/ui/ErrorText";
import Input from "@/components/ui/Input";
import PageHeader from "@/components/ui/PageHeader";
import { aiPageCheck, getAiStatus, listAiAudits } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { formatDate } from "@/lib/format";
import type { AiStatus, PageAudit } from "@/lib/types";

const VERDICT_TONE: Record<string, BadgeTone> = {
  ok: "success",
  warning: "warning",
  problem: "danger",
};

export default function AiCheckPage() {
  const { refresh } = useAuth();
  const [status, setStatus] = useState<AiStatus | null>(null);
  const [url, setUrl] = useState("");
  const [result, setResult] = useState<PageAudit | null>(null);
  const [recent, setRecent] = useState<PageAudit[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    getAiStatus().then(setStatus).catch(() => {});
    listAiAudits(10).then(setRecent).catch(() => {});
  }, []);

  async function onCheck(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setResult(null);
    try {
      const a = await aiPageCheck(url);
      setResult(a);
      refresh();
      setRecent((cur) => [a, ...cur.filter((x) => x.id !== a.id)].slice(0, 10));
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="max-w-4xl space-y-6">
      <PageHeader
        title="AI Page Check"
        description="Inspect any URL for crawl or indexing blockers: noindex, robots.txt, canonicals, redirects, HTTP errors, and thin content."
      />

      {status && !status.allowed ? (
        <div className="flex items-center gap-2.5 rounded-xl border border-amber-200 bg-amber-50/90 px-4 py-3 text-sm text-amber-900">
          <ShieldAlert className="h-4 w-4 shrink-0 text-amber-600" />
          <span>AI page checks are not enabled for your account.</span>
        </div>
      ) : (
        <Card>
          <CardHeader>
            <CardTitle>Run page audit</CardTitle>
            {status && (
              <CardDescription>
                {status.enabled
                  ? `${status.cost_per_check} credit per check · Re-checking the same URL within ${status.cache_hours}h is free.`
                  : "AI is not configured on this server: rule-based technical check runs for free."}
              </CardDescription>
            )}
          </CardHeader>
          <CardContent className="space-y-4">
            <form onSubmit={onCheck} className="flex flex-wrap gap-2.5">
              <div className="min-w-72 flex-1">
                <Input
                  placeholder="https://yoursite.com/page"
                  icon={<Globe className="h-4 w-4" />}
                  required
                  value={url}
                  onChange={(e) => setUrl(e.target.value)}
                />
              </div>
              <Button type="submit" loading={busy}>
                <Sparkles className="h-4 w-4" />
                {busy ? "Checking… (up to ~30s)" : "Check page"}
              </Button>
            </form>

            {busy && (
              <div className="flex items-center gap-2.5 rounded-xl border border-indigo-100 bg-indigo-50/50 px-4 py-3 text-sm text-indigo-900">
                <Loader2 className="h-4 w-4 animate-spin text-indigo-600" />
                <span>Fetching HTML, checking robots.txt, and analyzing indexing signals…</span>
              </div>
            )}

            <ErrorText message={error} />
          </CardContent>
        </Card>
      )}

      {result && (
        <Card>
          <CardHeader>
            <CardTitle className="font-mono text-sm break-all">{result.url}</CardTitle>
          </CardHeader>
          <CardContent>
            <AuditResult audit={result} />
          </CardContent>
        </Card>
      )}

      {recent.length > 0 && (
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <History className="h-4 w-4 text-slate-500" />
              <CardTitle>Recent checks</CardTitle>
            </div>
            <CardDescription>Click any past audit to view its full breakdown.</CardDescription>
          </CardHeader>
          <ul className="divide-y divide-slate-100 text-sm">
            {recent.map((a) => (
              <li key={a.id}>
                <button
                  type="button"
                  onClick={() => {
                    setResult(a);
                    setUrl(a.url);
                  }}
                  className="flex w-full cursor-pointer items-center justify-between gap-3 px-5 py-3 text-left transition-colors hover:bg-slate-50/80"
                >
                  <span className="truncate font-mono text-xs text-slate-800">{a.url}</span>
                  <span className="flex shrink-0 items-center gap-2.5">
                    <Badge tone={VERDICT_TONE[a.analysis.verdict] ?? "neutral"}>
                      {a.analysis.verdict}
                    </Badge>
                    <span className="text-xs text-slate-500">{formatDate(a.created_at)}</span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
}
