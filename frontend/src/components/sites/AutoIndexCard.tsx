"use client";

import { AlertTriangle, RefreshCw, RotateCw, Save, Zap } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { toast } from "sonner";

import Badge from "@/components/ui/Badge";
import Button from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import CopyField from "@/components/ui/CopyField";
import ErrorText from "@/components/ui/ErrorText";
import Input from "@/components/ui/Input";
import { getAutoIndex, rotateSyncHook, saveAutoIndex, syncAutoIndex } from "@/lib/api";
import { formatDate, timeAgo } from "@/lib/format";
import type { AutoIndex, Site } from "@/lib/types";
import { usePolling } from "@/lib/usePolling";

function Check({
  checked,
  onChange,
  label,
  hint,
}: {
  checked: boolean;
  onChange: (v: boolean) => void;
  label: string;
  hint?: React.ReactNode;
}) {
  return (
    <label className="flex cursor-pointer items-start gap-2.5">
      <input
        type="checkbox"
        checked={checked}
        onChange={(e) => onChange(e.target.checked)}
        className="mt-0.5 h-4 w-4 rounded border-slate-300 text-indigo-600"
      />
      <span>
        <span className="text-sm font-medium text-slate-800">{label}</span>
        {hint && <span className="block text-xs text-slate-500">{hint}</span>}
      </span>
    </label>
  );
}

export default function AutoIndexCard({ site, onChange }: { site: Site; onChange?: () => void }) {
  const [cfg, setCfg] = useState<AutoIndex | null>(null);
  const [form, setForm] = useState({ sitemap_url: "", indexnow: true, gsc_sitemap: true, skip_existing: false });
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const [watchUntil, setWatchUntil] = useState(0);

  const lastSync = useRef<string | null | undefined>(undefined);

  const load = useCallback(() => {
    getAutoIndex(site.id)
      .then((c) => {
        if (lastSync.current !== undefined && lastSync.current !== c.last_synced_at) onChange?.();
        lastSync.current = c.last_synced_at;
        setCfg(c);
      })
      .catch((e) => setError(e.message));
  }, [site.id, onChange]);

  useEffect(() => {
    getAutoIndex(site.id)
      .then((c) => {
        lastSync.current = c.last_synced_at;
        setCfg(c);
        setForm({
          sitemap_url: c.sitemap_url,
          indexnow: c.indexnow,
          gsc_sitemap: c.gsc_sitemap,
          skip_existing: c.skip_existing,
        });
      })
      .catch((e) => setError(e.message));
  }, [site.id]);

  // Fast refresh for 2 minutes after a sync is started, then every 30s.
  usePolling(load, !!cfg?.enabled, Date.now() < watchUntil ? 4000 : 30_000);

  async function save(enabled: boolean) {
    setSaving(true);
    setError(null);
    try {
      const c = await saveAutoIndex(site.id, { enabled, ...form, sitemap_url: form.sitemap_url || null });
      setCfg(c);
      if (enabled && !cfg?.enabled) {
        setWatchUntil(Date.now() + 120_000);
        toast.success("Auto-indexing is on. Reading your sitemap now…");
      } else {
        toast.success(enabled ? "Settings saved" : "Auto-indexing turned off");
      }
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setSaving(false);
    }
  }

  async function syncNow() {
    setSyncing(true);
    try {
      const r = await syncAutoIndex(site.id);
      (r.queued ? toast.info : toast.warning)(r.message);
      if (r.queued) setWatchUntil(Date.now() + 120_000);
    } catch (e) {
      toast.error((e as Error).message);
    } finally {
      setSyncing(false);
    }
  }

  async function rotate() {
    try {
      setCfg(await rotateSyncHook(site.id));
      toast.success("New webhook URL created. Update it in your host.");
    } catch (e) {
      toast.error((e as Error).message);
    }
  }

  if (!cfg) {
    return error ? <ErrorText message={error} /> : null;
  }

  return (
    <Card className={cfg.enabled ? "border-indigo-200" : undefined}>
      <CardHeader>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Zap className="h-4.5 w-4.5 text-indigo-600" />
            <CardTitle>Auto-indexing</CardTitle>
            {cfg.enabled ? <Badge tone="success" dot>On</Badge> : <Badge>Off</Badge>}
          </div>
          {cfg.enabled && (
            <Button variant="secondary" size="sm" onClick={syncNow} loading={syncing}>
              <RefreshCw className="h-3.5 w-3.5" />
              Sync now
            </Button>
          )}
        </div>
        <CardDescription>
          Add a page to your sitemap and it is picked up automatically: checked, sent to Bing &amp; Yandex,
          and Google is told to re-read your sitemap. Every step shows up in the timeline below.
        </CardDescription>
      </CardHeader>

      <CardContent className="space-y-5">
        {cfg.enabled && (
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            {[
              ["In sitemap", cfg.in_sitemap],
              ["Auto-submitted", cfg.submitted],
              ["Waiting", cfg.pending],
              ["Last sync", cfg.last_synced_at ? timeAgo(cfg.last_synced_at) : "—"],
            ].map(([label, value]) => (
              <div key={label} className="rounded-lg border border-slate-200/80 bg-slate-50/60 px-3 py-2">
                <div className="text-xs text-slate-500">{label}</div>
                <div className="text-sm font-semibold text-slate-900 tabular-nums">{value}</div>
              </div>
            ))}
          </div>
        )}

        {cfg.last_sync_error && (
          <div className="flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50/70 px-3 py-2 text-xs text-rose-800">
            <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
            <span>Last sync failed: {cfg.last_sync_error}</span>
          </div>
        )}

        <div className="space-y-1.5">
          <label className="text-xs font-semibold text-slate-700">Sitemap URL</label>
          <Input
            value={form.sitemap_url}
            onChange={(e) => setForm({ ...form, sitemap_url: e.target.value })}
            placeholder={`https://${site.domain}/sitemap.xml`}
          />
          <p className="text-xs text-slate-500">
            Read every {cfg.sync_every_hours} hours, on “Sync now”, and after each deploy (webhook below).
          </p>
        </div>

        <div className="space-y-3">
          <Check
            checked={form.indexnow}
            onChange={(v) => setForm({ ...form, indexnow: v })}
            label="Send new & updated pages to Bing / Yandex (IndexNow)"
            hint={
              cfg.indexnow_ready
                ? "1 credit per URL, refunded if it fails."
                : <span className="text-amber-700">Verify IndexNow above first, or these URLs will be skipped.</span>
            }
          />
          <Check
            checked={form.gsc_sitemap}
            onChange={(v) => setForm({ ...form, gsc_sitemap: v })}
            label="Re-submit the sitemap to Google Search Console when it changes"
            hint={
              cfg.google_ready
                ? "Free. Google re-reads the sitemap and finds the new pages."
                : <span className="text-amber-700">Verify Google above or connect Search Console first.</span>
            }
          />
          {!cfg.enabled && (
            <Check
              checked={form.skip_existing}
              onChange={(v) => setForm({ ...form, skip_existing: v })}
              label="Don’t submit pages that are already in the sitemap"
              hint="Only pages added from now on are submitted. Saves credits on big sites."
            />
          )}
        </div>

        <ErrorText message={error} />

        <div className="flex flex-wrap gap-2">
          {cfg.enabled ? (
            <>
              <Button onClick={() => save(true)} loading={saving}>
                <Save className="h-3.5 w-3.5" />
                Save
              </Button>
              <Button variant="secondary" onClick={() => save(false)} disabled={saving}>
                Turn off
              </Button>
            </>
          ) : (
            <Button onClick={() => save(true)} loading={saving}>
              <Zap className="h-3.5 w-3.5" />
              Turn on auto-indexing
            </Button>
          )}
        </div>

        {cfg.enabled && cfg.hook_url && (
          <div className="space-y-1.5 border-t border-slate-100 pt-4">
            <div className="flex items-center justify-between gap-2">
              <label className="text-xs font-semibold text-slate-700">Deploy webhook (optional, instant)</label>
              <button
                type="button"
                onClick={rotate}
                className="inline-flex cursor-pointer items-center gap-1 text-xs text-slate-500 hover:text-slate-800"
              >
                <RotateCw className="h-3 w-3" />
                New URL
              </button>
            </div>
            <CopyField value={cfg.hook_url} label="Webhook URL" />
            <p className="text-xs text-slate-500">
              Netlify: Site settings → Build &amp; deploy → Deploy notifications → Outgoing webhook →
              “Deploy succeeded” → paste this URL. Works once this app is reachable from the internet.
              Keep it secret.
            </p>
          </div>
        )}
        {cfg.last_synced_at && (
          <p className="text-xs text-slate-400">Last sync {formatDate(cfg.last_synced_at)}</p>
        )}
      </CardContent>
    </Card>
  );
}
