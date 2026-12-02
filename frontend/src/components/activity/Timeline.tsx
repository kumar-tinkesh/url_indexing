"use client";

import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ExternalLink,
  Info,
  MousePointerClick,
  XCircle,
} from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { urlPageHref } from "@/lib/api";
import { cn } from "@/lib/cn";
import { formatDate, timeAgo } from "@/lib/format";
import type { ActivityEvent, EventLevel } from "@/lib/types";

const LEVELS: Record<EventLevel, { icon: typeof Info; ring: string; text: string; label: string }> = {
  success: { icon: CheckCircle2, ring: "bg-emerald-50 text-emerald-600 ring-emerald-200", text: "text-slate-800", label: "Done" },
  info: { icon: Info, ring: "bg-sky-50 text-sky-600 ring-sky-200", text: "text-slate-800", label: "Info" },
  warning: { icon: AlertTriangle, ring: "bg-amber-50 text-amber-600 ring-amber-200", text: "text-slate-800", label: "Warning" },
  error: { icon: XCircle, ring: "bg-rose-50 text-rose-600 ring-rose-200", text: "text-rose-800", label: "Error" },
  action: { icon: MousePointerClick, ring: "bg-indigo-50 text-indigo-600 ring-indigo-200", text: "text-indigo-900", label: "Your action" },
};

function RefLink({ href, label }: { href: string; label: string }) {
  const cls =
    "inline-flex items-center gap-1 rounded-md border border-slate-200 bg-white px-2 py-0.5 text-xs font-medium text-slate-700 shadow-2xs transition-colors hover:border-indigo-300 hover:text-indigo-700";
  if (href.startsWith("/")) {
    return (
      <Link href={href} className={cls}>
        {label}
      </Link>
    );
  }
  return (
    <a href={href} target="_blank" rel="noreferrer" className={cls}>
      {label}
      <ExternalLink className="h-3 w-3 text-slate-400" />
    </a>
  );
}

function EventRow({ e, showUrl, last }: { e: ActivityEvent; showUrl: boolean; last: boolean }) {
  const [open, setOpen] = useState(false);
  const lv = LEVELS[e.level] ?? LEVELS.info;
  const Icon = lv.icon;
  const hasData = e.data && Object.keys(e.data).length > 0;

  return (
    <li className="relative flex gap-3 pb-5">
      {!last && <span className="absolute top-8 bottom-0 left-[15px] w-px bg-slate-200" aria-hidden />}
      <span className={cn("relative flex h-8 w-8 shrink-0 items-center justify-center rounded-full ring-1", lv.ring)}>
        <Icon className="h-4 w-4" />
      </span>
      <div className="min-w-0 flex-1 pt-1">
        <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-0.5">
          <p className={cn("text-sm font-medium", lv.text)}>{e.message}</p>
          <time className="shrink-0 text-xs text-slate-400" title={formatDate(e.created_at)} dateTime={e.created_at}>
            {timeAgo(e.created_at)}
          </time>
        </div>
        {showUrl && e.url && (
          <Link
            href={urlPageHref(e.url)}
            className="mt-0.5 block truncate font-mono text-xs text-slate-500 hover:text-indigo-600 hover:underline"
          >
            {e.url}
          </Link>
        )}
        {(e.ref_url || hasData) && (
          <div className="mt-1.5 flex flex-wrap items-center gap-2">
            {e.ref_url && <RefLink href={e.ref_url} label={e.ref_label || "Open"} />}
            {hasData && (
              <button
                type="button"
                onClick={() => setOpen((o) => !o)}
                className="inline-flex cursor-pointer items-center gap-0.5 text-xs text-slate-500 hover:text-slate-800"
              >
                Raw details
                <ChevronDown className={cn("h-3 w-3 transition-transform", open && "rotate-180")} />
              </button>
            )}
          </div>
        )}
        {open && hasData && (
          <pre className="mt-2 max-h-60 overflow-auto rounded-lg border border-slate-200 bg-slate-50 p-2.5 text-[11px] leading-relaxed text-slate-700">
            {JSON.stringify(e.data, null, 2)}
          </pre>
        )}
      </div>
    </li>
  );
}

/** Vertical timeline. Pass events in the order they should be shown. */
export default function Timeline({
  events,
  showUrl = false,
  empty = "Nothing has happened yet.",
}: {
  events: ActivityEvent[];
  showUrl?: boolean;
  empty?: string;
}) {
  if (events.length === 0) return <p className="py-4 text-sm text-slate-500">{empty}</p>;
  return (
    <ol className="pt-1">
      {events.map((e, i) => (
        <EventRow key={e.id} e={e} showUrl={showUrl} last={i === events.length - 1} />
      ))}
    </ol>
  );
}
