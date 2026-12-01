"use client";

import { AlertCircle, AlertTriangle, CheckCircle2, ChevronDown, ChevronUp, Sparkles, Wrench } from "lucide-react";
import { useState } from "react";

import Badge, { type BadgeTone } from "@/components/ui/Badge";
import { formatDate } from "@/lib/format";
import type { PageAudit } from "@/lib/types";

const VERDICT: Record<string, { label: string; tone: BadgeTone; icon: React.ReactNode }> = {
  ok: {
    label: "No blockers found",
    tone: "success",
    icon: <CheckCircle2 className="h-3.5 w-3.5" />,
  },
  warning: {
    label: "Could be improved",
    tone: "warning",
    icon: <AlertTriangle className="h-3.5 w-3.5" />,
  },
  problem: {
    label: "Problem found",
    tone: "danger",
    icon: <AlertCircle className="h-3.5 w-3.5" />,
  },
};

const SEVERITY: Record<string, { box: string; badge: BadgeTone }> = {
  high: { box: "border-rose-200 bg-rose-50/70", badge: "danger" },
  medium: { box: "border-amber-200 bg-amber-50/70", badge: "warning" },
  low: { box: "border-slate-200 bg-slate-50/70", badge: "neutral" },
};

const FACT_LABELS: [string, string][] = [
  ["status", "HTTP status"],
  ["final_url", "Final URL"],
  ["title", "Title"],
  ["word_count", "Words"],
  ["canonical", "Canonical"],
  ["meta_robots", "Meta robots"],
  ["x_robots_tag", "X-Robots-Tag"],
  ["robots_txt_allows_googlebot", "robots.txt allows Googlebot"],
  ["internal_links", "Internal links"],
  ["fetch_error", "Fetch error"],
];

export default function AuditResult({ audit }: { audit: PageAudit }) {
  const [showFacts, setShowFacts] = useState(false);
  const { analysis: a } = audit;
  const v = VERDICT[a.verdict] ?? VERDICT.warning;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone={v.tone}>
            {v.icon}
            {v.label}
          </Badge>
          <Badge tone={audit.source === "llm" ? "indigo" : "neutral"}>
            <Sparkles className="h-3 w-3" />
            {audit.source === "llm" ? "AI analysis" : "Rule-based check"}
          </Badge>
        </div>
        <span className="text-xs text-slate-500">
          {formatDate(audit.created_at)}
          {audit.cached
            ? " · Reused recent result (free)"
            : audit.credits_charged
              ? ` · ${audit.credits_charged} credit`
              : ""}
        </span>
      </div>

      {typeof audit.google?.index_detail === "string" && (
        <div className="rounded-lg border border-slate-200 bg-slate-50/80 px-3.5 py-2.5 text-sm text-slate-700">
          <span className="font-medium text-slate-900">Google says:</span> {audit.google.index_detail}
        </div>
      )}

      <p className="text-sm leading-relaxed text-slate-700">{a.summary}</p>

      {a.issues.length > 0 && (
        <div className="space-y-2.5">
          <h4 className="text-xs font-semibold tracking-wider text-slate-500 uppercase">
            Issues detected ({a.issues.length})
          </h4>
          <ul className="space-y-2.5">
            {a.issues.map((i, n) => {
              const sev = SEVERITY[i.severity] ?? SEVERITY.low;
              return (
                <li key={n} className={`rounded-xl border p-3.5 text-sm ${sev.box}`}>
                  <div className="flex flex-wrap items-center gap-2 font-semibold text-slate-900">
                    <Badge tone={sev.badge}>{i.severity.toUpperCase()}</Badge>
                    <span>{i.title}</span>
                  </div>
                  {i.evidence && (
                    <p className="mt-1.5 font-mono text-xs text-slate-600">{i.evidence}</p>
                  )}
                  {i.fix && (
                    <div className="mt-2 flex items-start gap-1.5 text-xs font-medium text-slate-800">
                      <Wrench className="mt-0.5 h-3.5 w-3.5 shrink-0 text-indigo-600" />
                      <span>Fix: {i.fix}</span>
                    </div>
                  )}
                </li>
              );
            })}
          </ul>
        </div>
      )}

      {a.next_steps.length > 0 && (
        <div className="rounded-xl border border-indigo-100 bg-indigo-50/40 p-4">
          <h4 className="mb-2 text-xs font-semibold tracking-wider text-indigo-900 uppercase">
            Recommended next steps
          </h4>
          <ol className="list-decimal space-y-1.5 pl-5 text-sm text-slate-700">
            {a.next_steps.map((s, n) => (
              <li key={n}>{s}</li>
            ))}
          </ol>
        </div>
      )}

      <div>
        <button
          type="button"
          onClick={() => setShowFacts((x) => !x)}
          className="inline-flex cursor-pointer items-center gap-1 text-xs font-medium text-slate-500 transition-colors hover:text-slate-900"
        >
          {showFacts ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
          {showFacts ? "Hide" : "Show"} raw page facts
        </button>
        {showFacts && (
          <dl className="mt-2.5 grid grid-cols-1 gap-2 rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-xs sm:grid-cols-[180px_1fr]">
            {FACT_LABELS.filter(([k]) => audit.facts[k] !== undefined && audit.facts[k] !== null).map(
              ([k, label]) => (
                <div key={k} className="contents">
                  <dt className="font-medium text-slate-500">{label}</dt>
                  <dd className="font-mono break-all text-slate-800">{String(audit.facts[k])}</dd>
                </div>
              ),
            )}
          </dl>
        )}
      </div>
    </div>
  );
}
