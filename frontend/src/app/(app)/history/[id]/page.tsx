"use client";

import {
  CheckCircle2,
  Coins,
  Download,
  Globe,
  RefreshCw,
  RotateCcw,
  SearchCheck,
  XCircle,
} from "lucide-react";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { toast } from "sonner";

import IndexCheckNotice from "@/components/submissions/IndexCheckNotice";
import StatusPill from "@/components/submissions/StatusPill";
import UrlRow from "@/components/submissions/UrlRow";
import Badge from "@/components/ui/Badge";
import Button from "@/components/ui/Button";
import ErrorText from "@/components/ui/ErrorText";
import PageHeader from "@/components/ui/PageHeader";
import StatCard from "@/components/ui/StatCard";
import {
  getAiStatus,
  getIndexCheckStatus,
  getSubmission,
  recheckSubmission,
  submissionCsvUrl,
} from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { cn } from "@/lib/cn";
import { ENGINE_LABELS, formatDate } from "@/lib/format";
import type { IndexCheckStatus, SubmissionDetail, UrlItem } from "@/lib/types";
import { usePolling } from "@/lib/usePolling";

type Filter = "all" | "submitted" | "failed" | "indexed" | "not_indexed";

const FILTERS: { value: Filter; label: string; match: (u: UrlItem) => boolean }[] = [
  { value: "all", label: "All", match: () => true },
  { value: "submitted", label: "Submitted", match: (u) => u.submit_status === "submitted" },
  { value: "failed", label: "Failed", match: (u) => u.submit_status === "failed" },
  { value: "indexed", label: "Indexed", match: (u) => u.index_status === "indexed" },
  { value: "not_indexed", label: "Not indexed", match: (u) => u.index_status === "not_indexed" },
];

export default function SubmissionDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { refresh: refreshUser } = useAuth();
  const [sub, setSub] = useState<SubmissionDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<Filter>("all");
  const [checkStatus, setCheckStatus] = useState<IndexCheckStatus | null>(null);
  const [recheckMsg, setRecheckMsg] = useState<string | null>(null);
  const [rechecking, setRechecking] = useState(false);
  const [pollUntil, setPollUntil] = useState(0);
  const [aiAllowed, setAiAllowed] = useState(false);

  const running = sub?.status === "queued" || sub?.status === "processing";
  const lastStatus = useRef<string | null>(null);

  const load = useCallback(() => {
    getSubmission(Number(id))
      .then((s) => {
        const prev = lastStatus.current;
        lastStatus.current = s.status;
        if (prev && prev !== s.status && (s.status === "done" || s.status === "failed")) refreshUser();
        setSub(s);
      })
      .catch((e) => setError(e.message));
  }, [id, refreshUser]);

  useEffect(load, [load]);
  useEffect(() => {
    getIndexCheckStatus().then(setCheckStatus).catch(() => {});
    getAiStatus().then((st) => setAiAllowed(st.allowed)).catch(() => {});
  }, []);
  usePolling(load, running || Date.now() < pollUntil);

  async function checkNow() {
    setRechecking(true);
    setRecheckMsg(null);
    try {
      const { queued } = await recheckSubmission(Number(id));
      const msg = queued
        ? `Checking ${queued} URL(s)… results appear here in a minute.`
        : "Nothing to check right now. Each URL can be checked once per hour.";
      setRecheckMsg(msg);
      toast.info(msg);
      if (queued) setPollUntil(Date.now() + 2 * 60 * 1000);
    } catch (err) {
      const msg = (err as Error).message;
      setRecheckMsg(msg);
      toast.error(msg);
    } finally {
      setRechecking(false);
    }
  }

  if (error) return <ErrorText message={error} />;
  if (!sub) return <p className="text-sm text-slate-500">Loading submission…</p>;

  const urls = sub.urls.filter(FILTERS.find((f) => f.value === filter)!.match);
  const totalChecks = checkStatus?.days.length ?? 3;
  const canRecheck =
    sub.index_checker !== null &&
    !!checkStatus?.allowed &&
    sub.urls.some((u) => u.submit_status === "submitted" && u.index_status !== "indexed");

  return (
    <div className="space-y-6">
      <PageHeader
        backHref="/history"
        backLabel="Back to History"
        title={`Submission #${sub.id}`}
        description={`${ENGINE_LABELS[sub.engine]} · Submitted ${formatDate(sub.created_at)}`}
        badge={
          <div className="flex items-center gap-2">
            <StatusPill status={sub.status} />
            {running && (
              <Badge tone="info">
                <RefreshCw className="h-3 w-3 animate-spin" />
                Updating
              </Badge>
            )}
          </div>
        }
        actions={
          <a
            href={submissionCsvUrl(sub.id)}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 shadow-2xs transition-colors hover:bg-slate-50 hover:text-slate-900"
          >
            <Download className="h-4 w-4 text-slate-500" />
            Export CSV
          </a>
        }
      />

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-5">
        <StatCard
          label="Total URLs"
          value={sub.total_urls}
          icon={<Globe className="h-4 w-4" />}
        />
        <StatCard
          label="Submitted"
          value={sub.submitted_count}
          icon={<CheckCircle2 className="h-4 w-4" />}
          tone="emerald"
        />
        <StatCard
          label="Failed"
          value={sub.failed_count}
          icon={<XCircle className="h-4 w-4" />}
          tone="rose"
        />
        <StatCard
          label="Indexed"
          value={sub.indexed_count}
          icon={<SearchCheck className="h-4 w-4" />}
          tone="indigo"
        />
        <StatCard
          label="Net credits"
          value={sub.credits_used - sub.credits_refunded}
          hint={`${sub.credits_used} charged · ${sub.credits_refunded} refunded`}
          icon={<Coins className="h-4 w-4" />}
          tone="amber"
        />
      </div>

      <div className="space-y-3">
        <IndexCheckNotice status={checkStatus} checker={sub.index_checker} />
        {canRecheck && (
          <div className="flex flex-wrap items-center gap-3">
            <Button variant="secondary" onClick={checkNow} loading={rechecking}>
              <RotateCcw className="h-3.5 w-3.5" />
              {rechecking ? "Queuing…" : "Check index now"}
            </Button>
            {recheckMsg && <span className="text-sm text-slate-600">{recheckMsg}</span>}
          </div>
        )}
      </div>

      <div className="flex flex-wrap gap-2">
        {FILTERS.map((f) => {
          const active = filter === f.value;
          const count = sub.urls.filter(f.match).length;
          return (
            <button
              key={f.value}
              type="button"
              onClick={() => setFilter(f.value)}
              className={cn(
                "cursor-pointer rounded-lg px-3 py-1.5 text-xs font-medium transition-colors",
                active
                  ? "bg-indigo-600 text-white shadow-2xs"
                  : "border border-slate-200 bg-white text-slate-600 hover:bg-slate-50 hover:text-slate-900",
              )}
            >
              {f.label}{" "}
              <span className={cn("ml-1 tabular-nums", active ? "text-indigo-100" : "text-slate-400")}>
                {count}
              </span>
            </button>
          );
        })}
      </div>

      <div className="overflow-x-auto rounded-xl border border-slate-200/80 bg-white shadow-xs">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-slate-100 bg-slate-50/70 text-xs font-semibold tracking-wider text-slate-500 uppercase">
            <tr>
              <th className="px-4 py-3">URL</th>
              <th className="px-4 py-3">Submit</th>
              <th className="px-4 py-3">Index</th>
              <th className="px-4 py-3">Details</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {urls.map((u) => (
              <UrlRow key={u.id} u={u} totalChecks={totalChecks} aiAllowed={aiAllowed} />
            ))}
            {urls.length === 0 && (
              <tr>
                <td colSpan={4} className="px-4 py-8 text-center text-sm text-slate-500">
                  No URLs match this filter.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
