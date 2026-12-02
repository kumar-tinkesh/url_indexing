"use client";

import { ExternalLink, RefreshCw, Search } from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";

import Timeline from "@/components/activity/Timeline";
import StatusPill from "@/components/submissions/StatusPill";
import Badge from "@/components/ui/Badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import ErrorText from "@/components/ui/ErrorText";
import PageHeader from "@/components/ui/PageHeader";
import { getUrlDetail } from "@/lib/api";
import { ENGINE_LABELS, formatDate } from "@/lib/format";
import type { UrlDetail } from "@/lib/types";
import { usePolling } from "@/lib/usePolling";

const REFRESH_MS = 30_000;

function LinkButton({ href, children }: { href: string; children: React.ReactNode }) {
  return (
    <a
      href={href}
      target="_blank"
      rel="noreferrer"
      className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 shadow-2xs transition-colors hover:border-indigo-300 hover:text-indigo-700"
    >
      {children}
      <ExternalLink className="h-3 w-3 text-slate-400" />
    </a>
  );
}

function UrlTimeline() {
  const url = useSearchParams().get("u") ?? "";
  const [detail, setDetail] = useState<UrlDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    if (!url) return;
    getUrlDetail(url)
      .then((d) => {
        setDetail(d);
        setError(null);
      })
      .catch((e) => setError(e.message));
  }, [url]);

  useEffect(load, [load]);
  usePolling(load, !!url, REFRESH_MS);

  if (!url) return <ErrorText message="No URL given." />;
  if (error && !detail) return <ErrorText message={error} />;
  if (!detail) return <p className="text-sm text-slate-500">Loading URL timeline…</p>;

  const t = detail.tracked;
  return (
    <div className="space-y-6">
      <PageHeader
        backHref={detail.site_id ? `/sites/${detail.site_id}` : "/history"}
        backLabel={detail.site_domain ? `Back to ${detail.site_domain}` : "Back"}
        title={<span className="font-mono text-lg break-all">{detail.url}</span>}
        description="Everything that happened to this URL, newest at the bottom. Updates every 30 seconds."
        badge={<StatusPill status={detail.index_status} />}
      />

      <div className="flex flex-wrap gap-2">
        <LinkButton href={detail.links.page}>Open page</LinkButton>
        <LinkButton href={detail.links.gsc_inspect}>Search Console inspect</LinkButton>
        <LinkButton href={detail.links.google_search}>
          <Search className="h-3 w-3" />
          Google
        </LinkButton>
        <LinkButton href={detail.links.bing_search}>
          <Search className="h-3 w-3" />
          Bing
        </LinkButton>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <div className="flex items-center justify-between gap-2">
              <CardTitle>Timeline</CardTitle>
              <span className="inline-flex items-center gap-1.5 text-xs text-slate-400">
                <RefreshCw className="h-3 w-3" />
                Live
              </span>
            </div>
            <CardDescription>Each step has a link so you can verify it yourself.</CardDescription>
          </CardHeader>
          <CardContent>
            <Timeline events={detail.events} empty="No events yet for this URL." />
          </CardContent>
        </Card>

        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>Engines</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {detail.submissions.length === 0 && (
                <p className="text-sm text-slate-500">Not submitted to any engine yet.</p>
              )}
              {detail.submissions.map((s) => (
                <div key={s.url_item_id} className="rounded-lg border border-slate-200/80 p-3 text-xs">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-slate-800">{ENGINE_LABELS[s.engine] ?? s.engine}</span>
                    <Link href={`/history/${s.submission_id}`} className="text-indigo-600 hover:underline">
                      #{s.submission_id}
                    </Link>
                  </div>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    <StatusPill status={s.submit_status} />
                    <StatusPill status={s.index_status} />
                  </div>
                  {s.submit_error && <p className="mt-1.5 text-rose-700">{s.submit_error}</p>}
                  {s.index_detail && <p className="mt-1.5 text-slate-500">{s.index_detail}</p>}
                  <p className="mt-1.5 text-slate-500">
                    {s.submitted_at && <>Sent {formatDate(s.submitted_at)}</>}
                    {s.next_check_at && s.index_status !== "indexed" && (
                      <> · Next check {formatDate(s.next_check_at)}</>
                    )}
                  </p>
                </div>
              ))}
            </CardContent>
          </Card>

          {t && (
            <Card>
              <CardHeader>
                <CardTitle>Sitemap</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-xs text-slate-600">
                <div>
                  {t.in_sitemap ? <Badge tone="success">In sitemap</Badge> : <Badge tone="warning">Removed from sitemap</Badge>}
                  {t.pending_submit && <Badge tone="info" className="ml-1.5">Waiting to submit</Badge>}
                </div>
                <p>First seen {formatDate(t.first_seen_at)}</p>
                <p>Last seen {formatDate(t.last_seen_at)}</p>
                {t.lastmod && <p>lastmod {t.lastmod}</p>}
                {t.last_submitted_at && <p>Auto-submitted {formatDate(t.last_submitted_at)}</p>}
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}

export default function UrlPage() {
  return (
    <Suspense fallback={<p className="text-sm text-slate-500">Loading…</p>}>
      <UrlTimeline />
    </Suspense>
  );
}
