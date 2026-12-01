"use client";

import { CheckCircle2, FileCode2, Send } from "lucide-react";
import { useEffect, useState } from "react";
import { toast } from "sonner";

import Badge from "@/components/ui/Badge";
import Button from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import ErrorText from "@/components/ui/ErrorText";
import Input from "@/components/ui/Input";
import { listSitemaps, submitSitemap } from "@/lib/api";
import { formatDate } from "@/lib/format";
import type { Site, Sitemap } from "@/lib/types";

export default function SitemapsCard({ site }: { site: Site }) {
  const [sitemaps, setSitemaps] = useState<Sitemap[] | null>(null);
  const [url, setUrl] = useState(`https://${site.domain}/sitemap.xml`);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState<string | null>(null);

  useEffect(() => {
    listSitemaps(site.id)
      .then(setSitemaps)
      .catch((e) => setError(e.message));
  }, [site.id]);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setDone(null);
    try {
      setSitemaps(await submitSitemap(site.id, url));
      setDone("Submitted to Google Search Console.");
      toast.success("Sitemap submitted to Search Console");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2">
          <FileCode2 className="h-4.5 w-4.5 text-indigo-600" />
          <CardTitle>Sitemaps</CardTitle>
        </div>
        <CardDescription>
          Submit your XML sitemap to Google Search Console so Google discovers all your pages.
        </CardDescription>
      </CardHeader>

      <CardContent className="space-y-4">
        <form onSubmit={onSubmit} className="flex flex-wrap gap-2.5">
          <div className="min-w-64 flex-1">
            <Input
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              placeholder={`https://${site.domain}/sitemap.xml`}
              required
            />
          </div>
          <Button type="submit" loading={busy}>
            <Send className="h-3.5 w-3.5" />
            {busy ? "Submitting…" : "Submit sitemap"}
          </Button>
        </form>

        <ErrorText message={error} />

        {done && (
          <div className="flex items-center gap-2 text-xs font-medium text-emerald-700">
            <CheckCircle2 className="h-4 w-4" />
            <span>{done}</span>
          </div>
        )}

        {sitemaps && sitemaps.length === 0 && (
          <p className="text-sm text-slate-500">No sitemaps registered in Search Console yet.</p>
        )}

        {sitemaps && sitemaps.length > 0 && (
          <div className="overflow-x-auto rounded-lg border border-slate-200/80">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-100 bg-slate-50/70 text-xs font-semibold tracking-wider text-slate-500 uppercase">
                <tr>
                  <th className="px-3.5 py-2.5">Sitemap</th>
                  <th className="px-3.5 py-2.5">Submitted</th>
                  <th className="px-3.5 py-2.5">Last read</th>
                  <th className="px-3.5 py-2.5 text-right">URLs</th>
                  <th className="px-3.5 py-2.5 text-right">Issues</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {sitemaps.map((s) => (
                  <tr key={s.path} className="hover:bg-slate-50/60">
                    <td className="px-3.5 py-2.5 font-mono text-xs break-all text-slate-800">
                      {s.path}
                    </td>
                    <td className="px-3.5 py-2.5 whitespace-nowrap text-xs text-slate-600">
                      {s.last_submitted ? formatDate(s.last_submitted) : "—"}
                    </td>
                    <td className="px-3.5 py-2.5 whitespace-nowrap text-xs text-slate-600">
                      {s.is_pending ? (
                        <Badge tone="info">Pending</Badge>
                      ) : s.last_downloaded ? (
                        formatDate(s.last_downloaded)
                      ) : (
                        "—"
                      )}
                    </td>
                    <td className="px-3.5 py-2.5 text-right text-xs font-medium text-slate-900 tabular-nums">
                      {s.urls_submitted ?? "—"}
                    </td>
                    <td className="px-3.5 py-2.5 text-right text-xs tabular-nums">
                      {s.errors || s.warnings ? (
                        <Badge tone="warning">
                          {s.errors} err, {s.warnings} warn
                        </Badge>
                      ) : (
                        <Badge tone="success">None</Badge>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
