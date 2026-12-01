"use client";

import { ArrowRight, Globe, Plus } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import StatusBadge from "@/components/sites/StatusBadge";
import Button from "@/components/ui/Button";
import { Card, CardContent } from "@/components/ui/Card";
import EmptyState from "@/components/ui/EmptyState";
import ErrorText from "@/components/ui/ErrorText";
import Input from "@/components/ui/Input";
import PageHeader from "@/components/ui/PageHeader";
import { addSite, listSites } from "@/lib/api";
import type { Site } from "@/lib/types";

export default function SitesPage() {
  const router = useRouter();
  const [sites, setSites] = useState<Site[] | null>(null);
  const [domain, setDomain] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    listSites().then(setSites).catch((e) => setError(e.message));
  }, []);

  async function onAdd(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const site = await addSite(domain);
      router.push(`/sites/${site.id}`);
    } catch (err) {
      setError((err as Error).message);
      setBusy(false);
    }
  }

  return (
    <div className="max-w-4xl space-y-6">
      <PageHeader
        title="My Sites"
        description="Add websites you own and verify them. URLs can only be submitted for verified sites."
      />

      <Card>
        <CardContent className="space-y-3">
          <form onSubmit={onAdd} className="flex flex-wrap gap-2.5">
            <div className="min-w-64 flex-1 sm:max-w-sm">
              <Input
                placeholder="example.com"
                icon={<Globe className="h-4 w-4" />}
                required
                value={domain}
                onChange={(e) => setDomain(e.target.value)}
              />
            </div>
            <Button type="submit" loading={busy}>
              <Plus className="h-4 w-4" />
              {busy ? "Adding…" : "Add site"}
            </Button>
          </form>
          <p className="text-xs text-slate-500">
            Note: <code className="font-mono">www.example.com</code> and{" "}
            <code className="font-mono">example.com</code> are separate hosts — add the exact host your
            URLs use.
          </p>
          <ErrorText message={error} />
        </CardContent>
      </Card>

      {sites?.length === 0 && (
        <EmptyState
          icon={<Globe className="h-5 w-5" />}
          title="No sites added yet"
          description="Add your first domain above to get Google Search Console and IndexNow verification instructions."
        />
      )}

      {sites && sites.length > 0 && (
        <div className="grid gap-3 sm:grid-cols-2">
          {sites.map((s) => (
            <Link
              key={s.id}
              href={`/sites/${s.id}`}
              className="group flex flex-col justify-between gap-4 rounded-xl border border-slate-200/80 bg-white p-4 shadow-xs transition-all hover:border-indigo-300 hover:shadow-sm"
            >
              <div className="flex items-center justify-between gap-2">
                <div className="flex min-w-0 items-center gap-2.5">
                  <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-slate-100 text-slate-600 transition-colors group-hover:bg-indigo-50 group-hover:text-indigo-600">
                    <Globe className="h-4 w-4" />
                  </span>
                  <span className="truncate font-semibold text-slate-900">{s.domain}</span>
                </div>
                <ArrowRight className="h-4 w-4 shrink-0 text-slate-400 transition-transform group-hover:translate-x-0.5 group-hover:text-indigo-600" />
              </div>
              <div className="flex flex-wrap gap-2">
                <StatusBadge ok={s.google_verified} label="Google" />
                <StatusBadge ok={s.indexnow_verified} label="IndexNow" />
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
