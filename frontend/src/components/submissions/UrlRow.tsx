"use client";

import { ExternalLink, History, Loader2, Sparkles } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";

import AuditResult from "@/components/ai/AuditResult";
import StatusPill from "@/components/submissions/StatusPill";
import ErrorText from "@/components/ui/ErrorText";
import { aiDiagnose, urlPageHref } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { formatDate } from "@/lib/format";
import type { PageAudit, UrlItem } from "@/lib/types";

function indexDetail(u: UrlItem, totalChecks: number): string {
  if (u.submit_status !== "submitted") return "";
  const parts = [`${u.check_count}/${totalChecks} checks`];
  if (u.last_crawl_at) parts.push(`Crawled ${formatDate(u.last_crawl_at)}`);
  if (u.last_checked_at) parts.push(`Last ${formatDate(u.last_checked_at)}`);
  if (u.next_check_at && u.index_status !== "indexed") parts.push(`Next ${formatDate(u.next_check_at)}`);
  return parts.join(" · ");
}

export default function UrlRow({
  u,
  totalChecks,
  aiAllowed,
}: {
  u: UrlItem;
  totalChecks: number;
  aiAllowed: boolean;
}) {
  const { refresh } = useAuth();
  const [open, setOpen] = useState(false);
  const [audit, setAudit] = useState<PageAudit | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const canDiagnose = aiAllowed && u.submit_status === "submitted" && u.index_status !== "indexed";

  // Google's status changed (e.g. now indexed): the old diagnosis is stale, drop it.
  useEffect(() => {
    setAudit(null);
    setError(null);
    setOpen(false);
  }, [u.index_status, u.index_detail]);

  async function diagnose() {
    setOpen(true);
    if (audit) return;
    setBusy(true);
    setError(null);
    try {
      setAudit(await aiDiagnose(u.id));
      refresh();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <tr className="align-top transition-colors hover:bg-slate-50/70">
        <td className="max-w-md px-4 py-3 break-all">
          <a
            href={u.url}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-start gap-1.5 font-mono text-xs text-slate-800 hover:text-indigo-600 hover:underline"
          >
            <span>{u.url}</span>
            <ExternalLink className="mt-0.5 h-3 w-3 shrink-0 text-slate-400" />
          </a>
          <Link
            href={urlPageHref(u.url)}
            className="mt-1 flex w-fit items-center gap-1 text-xs font-medium text-indigo-600 hover:underline"
          >
            <History className="h-3 w-3" />
            Timeline
          </Link>
        </td>
        <td className="px-4 py-3">
          <StatusPill status={u.submit_status} />
        </td>
        <td className="px-4 py-3">
          <StatusPill status={u.index_status} />
          {u.index_detail && <div className="mt-1 max-w-52 text-xs text-slate-500">{u.index_detail}</div>}
        </td>
        <td className="px-4 py-3 text-xs text-slate-500">
          {u.submit_error ? (
            <span className="text-rose-700">{u.submit_error}</span>
          ) : (
            <div className="space-y-1">
              {u.submitted_at && <div className="text-slate-600">Sent {formatDate(u.submitted_at)}</div>}
              <div>{indexDetail(u, totalChecks)}</div>
            </div>
          )}
          {canDiagnose && (
            <button
              type="button"
              onClick={open ? () => setOpen(false) : diagnose}
              className="mt-2 inline-flex cursor-pointer items-center gap-1 rounded-md border border-indigo-200 bg-indigo-50/70 px-2.5 py-1 text-xs font-medium text-indigo-700 transition-colors hover:bg-indigo-100"
            >
              <Sparkles className="h-3 w-3" />
              {open ? "Hide AI diagnosis" : "Why not indexed?"}
            </button>
          )}
        </td>
      </tr>
      {open && (
        <tr className="bg-slate-50/90">
          <td colSpan={4} className="px-4 py-4">
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-2xs">
              {busy && (
                <div className="flex items-center gap-2 text-sm text-slate-600">
                  <Loader2 className="h-4 w-4 animate-spin text-indigo-600" />
                  <span>Inspecting the page and asking AI… (up to ~30s)</span>
                </div>
              )}
              <ErrorText message={error} />
              {audit && <AuditResult audit={audit} />}
            </div>
          </td>
        </tr>
      )}
    </>
  );
}
