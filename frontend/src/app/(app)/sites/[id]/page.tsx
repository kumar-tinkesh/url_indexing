"use client";

import { History, Trash2 } from "lucide-react";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";

import ActivityFeed from "@/components/activity/ActivityFeed";
import AutoIndexCard from "@/components/sites/AutoIndexCard";
import GoogleSetup from "@/components/sites/GoogleSetup";
import IndexNowSetup from "@/components/sites/IndexNowSetup";
import SitemapsCard from "@/components/sites/SitemapsCard";
import StatusBadge from "@/components/sites/StatusBadge";
import TrackedUrlsCard from "@/components/sites/TrackedUrlsCard";
import Button from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import ErrorText from "@/components/ui/ErrorText";
import PageHeader from "@/components/ui/PageHeader";
import { deleteSite, getGscStatus, getSite, verifySite } from "@/lib/api";
import type { Site } from "@/lib/types";

export default function SiteDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const siteId = Number(id);
  const [site, setSite] = useState<Site | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [gscConnected, setGscConnected] = useState(false);
  const [syncCount, setSyncCount] = useState(0);
  const onSynced = useCallback(() => setSyncCount((n) => n + 1), []);

  useEffect(() => {
    getGscStatus()
      .then((s) => setGscConnected(s.connected && !s.last_error))
      .catch(() => {});
  }, []);

  useEffect(() => {
    getSite(siteId).then(setSite).catch((e) => setError(e.message));
  }, [siteId]);

  async function remove() {
    setDeleting(true);
    try {
      await deleteSite(siteId);
      toast.success("Site deleted");
      router.push("/sites");
    } catch (err) {
      setError((err as Error).message);
      setDeleting(false);
    }
  }

  if (error && !site) return <ErrorText message={error} />;
  if (!site) return <p className="text-sm text-slate-500">Loading site…</p>;

  return (
    <div className="max-w-4xl space-y-6">
      <PageHeader
        backHref="/sites"
        backLabel="Back to My Sites"
        title={site.domain}
        description="Verify domain ownership to submit URLs and manage sitemaps."
        badge={
          <div className="flex flex-wrap gap-2">
            <StatusBadge ok={site.google_verified} label="Google" />
            <StatusBadge ok={site.indexnow_verified} label="IndexNow" />
          </div>
        }
      />

      <div className="space-y-6">
        <GoogleSetup site={site} onVerify={async () => setSite(await verifySite(siteId, "google"))} />
        <IndexNowSetup site={site} onVerify={async () => setSite(await verifySite(siteId, "indexnow"))} />
        {(site.google_verified || gscConnected) && <SitemapsCard site={site} />}
        <AutoIndexCard site={site} onChange={onSynced} />
        <TrackedUrlsCard siteId={site.id} reloadKey={syncCount} />
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <History className="h-4.5 w-4.5 text-indigo-600" />
              <CardTitle>Activity</CardTitle>
            </div>
            <CardDescription>
              Everything that happened on {site.domain}: sitemap reads, submissions, index checks.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <ActivityFeed
              key={syncCount}
              siteId={site.id}
              limit={15}
              empty="No activity yet. Turn on auto-indexing or submit URLs to see updates here."
            />
          </CardContent>
        </Card>
      </div>

      <Card className="border-rose-200/80">
        <CardContent className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="text-sm font-semibold text-slate-900">Danger zone</h3>
              <p className="text-xs text-slate-500">
                Remove {site.domain} from your sites. Existing submission history is preserved.
              </p>
            </div>
            {!confirmDelete && (
              <Button variant="secondary" size="sm" onClick={() => setConfirmDelete(true)}>
                <Trash2 className="h-3.5 w-3.5 text-rose-600" />
                Delete site
              </Button>
            )}
          </div>
          <ErrorText message={error} />
          {confirmDelete && (
            <div className="flex flex-wrap items-center gap-3 rounded-lg border border-rose-200 bg-rose-50/80 px-4 py-3 text-sm">
              <span className="font-medium text-rose-900">Delete {site.domain}?</span>
              <Button variant="danger" size="sm" loading={deleting} onClick={remove}>
                Yes, delete
              </Button>
              <Button variant="secondary" size="sm" onClick={() => setConfirmDelete(false)}>
                Cancel
              </Button>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
