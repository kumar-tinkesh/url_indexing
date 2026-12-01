"use client";

import { ArrowRight, History as HistoryIcon, RefreshCw, Send } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import StatusPill from "@/components/submissions/StatusPill";
import Badge from "@/components/ui/Badge";
import EmptyState from "@/components/ui/EmptyState";
import PageHeader from "@/components/ui/PageHeader";
import Pager from "@/components/ui/Pager";
import { listSubmissions } from "@/lib/api";
import { ENGINE_LABELS, formatDate } from "@/lib/format";
import type { Page, Submission } from "@/lib/types";
import { usePolling } from "@/lib/usePolling";

const LIMIT = 20;

export default function HistoryPage() {
  const [offset, setOffset] = useState(0);
  const [page, setPage] = useState<Page<Submission> | null>(null);

  const load = useCallback(() => {
    listSubmissions(LIMIT, offset).then(setPage).catch(() => {});
  }, [offset]);

  useEffect(load, [load]);
  const hasActive = !!page?.items.some((s) => s.status === "queued" || s.status === "processing");
  usePolling(load, hasActive);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Submission history"
        description="Inspect batch progress, per-URL index status, and automatic credit refunds."
        badge={
          hasActive ? (
            <Badge tone="info">
              <RefreshCw className="h-3 w-3 animate-spin" />
              Live updates
            </Badge>
          ) : undefined
        }
        actions={
          <Link
            href="/submit"
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white shadow-xs transition-colors hover:bg-indigo-700"
          >
            <Send className="h-4 w-4" />
            Submit URLs
          </Link>
        }
      />

      {page?.items.length === 0 && (
        <EmptyState
          icon={<HistoryIcon className="h-5 w-5" />}
          title="No submissions yet"
          description="Queue your first batch of URLs to notify Google or IndexNow and track indexing."
          action={
            <Link
              href="/submit"
              className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
            >
              <Send className="h-4 w-4" />
              Submit URLs
            </Link>
          }
        />
      )}

      {page && page.items.length > 0 && (
        <div>
          <div className="overflow-x-auto rounded-xl border border-slate-200/80 bg-white shadow-xs">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-100 bg-slate-50/70 text-xs font-semibold tracking-wider text-slate-500 uppercase">
                <tr>
                  <th className="px-4 py-3">Batch</th>
                  <th className="px-4 py-3">Date</th>
                  <th className="px-4 py-3">Engine</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">URLs</th>
                  <th className="px-4 py-3 text-right">Submitted</th>
                  <th className="px-4 py-3 text-right">Failed</th>
                  <th className="px-4 py-3 text-right">Indexed</th>
                  <th className="px-4 py-3 text-right">Credits</th>
                  <th className="px-4 py-3" />
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {page.items.map((s) => (
                  <tr key={s.id} className="transition-colors hover:bg-slate-50/80">
                    <td className="px-4 py-3 font-mono text-xs font-semibold text-indigo-700">
                      <Link href={`/history/${s.id}`} className="hover:underline">
                        #{s.id}
                      </Link>
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap text-slate-600">
                      {formatDate(s.created_at)}
                    </td>
                    <td className="px-4 py-3 font-medium text-slate-800">
                      {ENGINE_LABELS[s.engine]}
                    </td>
                    <td className="px-4 py-3">
                      <StatusPill status={s.status} />
                    </td>
                    <td className="px-4 py-3 text-right font-medium text-slate-900 tabular-nums">
                      {s.total_urls}
                    </td>
                    <td className="px-4 py-3 text-right font-medium text-emerald-700 tabular-nums">
                      {s.submitted_count}
                    </td>
                    <td className="px-4 py-3 text-right font-medium text-rose-700 tabular-nums">
                      {s.failed_count}
                    </td>
                    <td className="px-4 py-3 text-right font-semibold text-indigo-700 tabular-nums">
                      {s.indexed_count}
                    </td>
                    <td className="px-4 py-3 text-right text-slate-700 tabular-nums">
                      {s.credits_used - s.credits_refunded}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Link
                        href={`/history/${s.id}`}
                        className="inline-flex items-center gap-1 text-xs font-semibold text-slate-600 hover:text-indigo-600"
                      >
                        Details
                        <ArrowRight className="h-3.5 w-3.5" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pager total={page.total} limit={LIMIT} offset={offset} onChange={setOffset} />
        </div>
      )}
    </div>
  );
}
