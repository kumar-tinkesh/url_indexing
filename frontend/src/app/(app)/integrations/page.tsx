"use client";

import { CheckCircle2, Globe, Link2, ShieldAlert, Unplug } from "lucide-react";
import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";
import { toast } from "sonner";

import Badge from "@/components/ui/Badge";
import Button from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import ErrorText from "@/components/ui/ErrorText";
import PageHeader from "@/components/ui/PageHeader";
import { gscConnect, gscDisconnect, gscProperties, getGscStatus } from "@/lib/api";
import { formatDate } from "@/lib/format";
import type { GscProperty, GscStatus } from "@/lib/types";

function Integrations() {
  const params = useSearchParams();
  const [status, setStatus] = useState<GscStatus | null>(null);
  const [props, setProps] = useState<GscProperty[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [confirm, setConfirm] = useState(false);

  const load = useCallback(() => {
    getGscStatus()
      .then((s) => {
        setStatus(s);
        if (s.connected && !s.last_error) {
          gscProperties().then(setProps).catch((e) => setError(e.message));
        } else {
          setProps(null);
        }
      })
      .catch((e) => setError(e.message));
  }, []);

  useEffect(load, [load]);

  async function connect() {
    setBusy(true);
    setError(null);
    try {
      window.location.href = (await gscConnect()).auth_url;
    } catch (err) {
      setError((err as Error).message);
      setBusy(false);
    }
  }

  async function disconnect() {
    setBusy(true);
    try {
      await gscDisconnect();
      setConfirm(false);
      toast.success("Google Search Console disconnected");
      load();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  const result = params.get("gsc");

  return (
    <div className="max-w-4xl space-y-6">
      <PageHeader
        title="Google Search Console"
        description="Connect your Google account for exact URL Inspection index status and sitemap management across every property you own."
      />

      {result === "connected" && (
        <div className="flex items-center gap-2.5 rounded-xl border border-emerald-200 bg-emerald-50/90 px-4 py-3 text-sm text-emerald-900">
          <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
          <span>Search Console connected successfully.</span>
        </div>
      )}
      {result === "error" && (
        <ErrorText message={params.get("reason") ?? "Connection failed"} />
      )}
      <ErrorText message={error} />

      {status && !status.configured && (
        <div className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50/90 px-4 py-3 text-sm text-amber-900">
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
          <span>
            Google OAuth isn&apos;t configured on this server yet (admin: set{" "}
            <code className="font-mono text-xs">GOOGLE_OAUTH_CLIENT_ID / SECRET</code>).
          </span>
        </div>
      )}

      {status && status.configured && !status.allowed && (
        <div className="flex items-center gap-2.5 rounded-xl border border-amber-200 bg-amber-50/90 px-4 py-3 text-sm text-amber-900">
          <ShieldAlert className="h-4 w-4 shrink-0 text-amber-600" />
          <span>Search Console integration is not enabled for your account.</span>
        </div>
      )}

      {status?.configured && status.allowed && (
        <Card>
          <CardHeader className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
                <Link2 className="h-5 w-5" />
              </span>
              <div>
                <CardTitle>OAuth Connection</CardTitle>
                <CardDescription>
                  {status.connected
                    ? `Connected as ${status.google_email ?? "Google account"}${status.connected_at ? ` · since ${formatDate(status.connected_at)}` : ""}`
                    : "Not connected yet"}
                </CardDescription>
              </div>
            </div>
            <Badge tone={status.connected ? "success" : "neutral"} dot>
              {status.connected ? "Connected" : "Disconnected"}
            </Badge>
          </CardHeader>

          <CardContent className="space-y-5">
            {status.connected ? (
              <>
                {status.last_error && (
                  <div className="space-y-3">
                    <ErrorText message={status.last_error} />
                    <Button onClick={connect} loading={busy}>
                      Reconnect Google account
                    </Button>
                  </div>
                )}

                {props && (
                  <div className="space-y-2.5">
                    <div className="flex items-center justify-between">
                      <h3 className="text-sm font-semibold text-slate-900">
                        Search Console properties ({props.length})
                      </h3>
                    </div>
                    {props.length === 0 ? (
                      <p className="text-sm text-slate-500">
                        This Google account has no Search Console properties.
                      </p>
                    ) : (
                      <ul className="divide-y divide-slate-100 rounded-xl border border-slate-200/80 text-sm">
                        {props.map((p) => (
                          <li
                            key={p.site_url}
                            className="flex items-center justify-between gap-3 px-4 py-2.5"
                          >
                            <span className="flex min-w-0 items-center gap-2">
                              <Globe className="h-3.5 w-3.5 shrink-0 text-slate-400" />
                              <code className="truncate font-mono text-xs text-slate-800">
                                {p.site_url}
                              </code>
                            </span>
                            <Badge tone="neutral">{p.permission.replace("site", "")}</Badge>
                          </li>
                        ))}
                      </ul>
                    )}
                    <p className="text-xs text-slate-500">
                      Add the matching domains under My Sites so their URLs are inspected automatically.
                    </p>
                  </div>
                )}

                <div className="border-t border-slate-100 pt-4">
                  {confirm ? (
                    <div className="flex flex-wrap items-center gap-3 rounded-lg border border-rose-200 bg-rose-50/80 px-4 py-3 text-sm">
                      <span className="font-medium text-rose-900">Disconnect and revoke access?</span>
                      <Button variant="danger" size="sm" onClick={disconnect} loading={busy}>
                        Disconnect
                      </Button>
                      <Button variant="secondary" size="sm" onClick={() => setConfirm(false)}>
                        Cancel
                      </Button>
                    </div>
                  ) : (
                    <Button variant="secondary" size="sm" onClick={() => setConfirm(true)}>
                      <Unplug className="h-3.5 w-3.5 text-rose-600" />
                      Disconnect account
                    </Button>
                  )}
                </div>
              </>
            ) : (
              <div className="space-y-4">
                <p className="text-sm leading-relaxed text-slate-600">
                  You&apos;ll be redirected to Google to grant Search Console access so IndexPulse can
                  inspect URLs and submit sitemaps without needing a service account. You can revoke
                  access anytime.
                </p>
                <Button onClick={connect} loading={busy}>
                  <Link2 className="h-4 w-4" />
                  {busy ? "Opening Google…" : "Connect Google Search Console"}
                </Button>
              </div>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}

export default function IntegrationsPage() {
  return (
    <Suspense>
      <Integrations />
    </Suspense>
  );
}
