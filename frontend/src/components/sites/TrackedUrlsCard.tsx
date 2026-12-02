"use client";

import { ArrowRight, ListChecks } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import StatusPill from "@/components/submissions/StatusPill";
import Badge from "@/components/ui/Badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import ErrorText from "@/components/ui/ErrorText";
import Pager from "@/components/ui/Pager";
import { listTrackedUrls, urlPageHref } from "@/lib/api";
import { timeAgo } from "@/lib/format";
import type { Page, TrackedUrl } from "@/lib/types";
import { usePolling } from "@/lib/usePolling";

const PAGE = 20;

/** URLs found in the site's sitemap, with their latest index status. `reloadKey` forces a refresh. */
export default function TrackedUrlsCard({ siteId, reloadKey = 0 }: { siteId: number; reloadKey?: number }) {
  const [page, setPage] = useState<Page<TrackedUrl> | null>(null);
  const [offset, setOffset] = useState(0);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    listTrackedUrls(siteId, PAGE, offset)
      .then(setPage)
      .catch((e) => setError(e.message));
  }, [siteId, offset]);

  useEffect(load, [load, reloadKey]);
  usePolling(load, true, 30_000);

  if (!page || page.total === 0) return error ? <ErrorText message={error} /> : null;

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2">
          <ListChecks className="h-4.5 w-4.5 text-indigo-600" />
          <CardTitle>Pages in your sitemap</CardTitle>
          <Badge>{page.total}</Badge>
        </div>
        <CardDescription>Newest first. Click a page to see its full timeline with proof links.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-3 p-0">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-100 bg-slate-50/70 text-xs font-semibold tracking-wider text-slate-500 uppercase">
              <tr>
                <th className="px-4 py-2.5">Page</th>
                <th className="px-4 py-2.5">Found</th>
                <th className="px-4 py-2.5">Status</th>
                <th className="px-4 py-2.5" />
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {page.items.map((t) => (
                <tr key={t.url} className="hover:bg-slate-50/60">
                  <td className="max-w-md px-4 py-2.5 font-mono text-xs break-all text-slate-800">{t.url}</td>
                  <td className="px-4 py-2.5 text-xs whitespace-nowrap text-slate-500">{timeAgo(t.first_seen_at)}</td>
                  <td className="px-4 py-2.5">
                    <div className="flex flex-wrap gap-1.5">
                      {!t.in_sitemap && <Badge tone="warning">Removed</Badge>}
                      {t.pending_submit ? (
                        <Badge tone="info">Waiting</Badge>
                      ) : t.last_submitted_at ? (
                        <StatusPill status={t.index_status} />
                      ) : (
                        <Badge>Not submitted</Badge>
                      )}
                    </div>
                  </td>
                  <td className="px-4 py-2.5 text-right">
                    <Link
                      href={urlPageHref(t.url)}
                      className="inline-flex items-center gap-1 text-xs font-semibold whitespace-nowrap text-indigo-600 hover:underline"
                    >
                      Timeline
                      <ArrowRight className="h-3 w-3" />
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {page.total > PAGE && (
          <div className="px-4 pb-4">
            <Pager total={page.total} limit={PAGE} offset={offset} onChange={setOffset} />
          </div>
        )}
      </CardContent>
    </Card>
  );
}
