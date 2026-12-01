"use client";

import { Trash2 } from "lucide-react";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { toast } from "sonner";

import GoogleSetup from "@/components/sites/GoogleSetup";
import IndexNowSetup from "@/components/sites/IndexNowSetup";
import SitemapsCard from "@/components/sites/SitemapsCard";
import StatusBadge from "@/components/sites/StatusBadge";
import Button from "@/components/ui/Button";
import { Card, CardContent } from "@/components/ui/Card";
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
