"use client";

import {
  Activity,
  ArrowRight,
  CheckCircle2,
  Coins,
  KeyRound,
  ShieldAlert,
  Sparkles,
  UserCheck,
  UserPlus,
  Users,
  UserX,
} from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";

import AuthGuard from "@/components/layout/AuthGuard";
import Badge from "@/components/ui/Badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import ErrorText from "@/components/ui/ErrorText";
import PageHeader from "@/components/ui/PageHeader";
import StatCard from "@/components/ui/StatCard";
import { adminOverview } from "@/lib/api";
import { formatDate } from "@/lib/format";
import type { AdminOverview } from "@/lib/types";

export default function AdminOverviewPage() {
  return (
    <AuthGuard adminOnly>
      <Overview />
    </AuthGuard>
  );
}

function Overview() {
  const [o, setO] = useState<AdminOverview | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    adminOverview().then(setO).catch((e) => setError(e.message));
  }, []);

  if (error) return <ErrorText message={error} />;
  if (!o) return <p className="text-sm text-slate-500">Loading admin overview…</p>;
  const pct = o.urls_submitted_total
    ? Math.round((o.urls_indexed_total / o.urls_submitted_total) * 100)
    : 0;

  return (
    <div className="space-y-8">
      <PageHeader
        title="Admin overview"
        description="Platform-wide user health, indexing throughput, and Google service account quotas."
        actions={
          <Link
            href="/admin/users"
            className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 shadow-2xs hover:bg-slate-50"
          >
            <Users className="h-4 w-4 text-indigo-600" />
            Manage users
          </Link>
        }
      />

      <section className="space-y-3">
        <h2 className="text-xs font-semibold tracking-wider text-slate-500 uppercase">Users</h2>
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-5">
          <StatCard label="Total" value={o.users_total} icon={<Users className="h-4 w-4" />} />
          <StatCard
            label="Active"
            value={o.users_active}
            icon={<UserCheck className="h-4 w-4" />}
            tone="emerald"
          />
          <StatCard
            label="Blocked"
            value={o.users_blocked}
            icon={<UserX className="h-4 w-4" />}
            tone="rose"
          />
          <StatCard
            label="Unconfirmed"
            value={o.users_unverified}
            icon={<ShieldAlert className="h-4 w-4" />}
            tone="amber"
          />
          <StatCard
            label="New (7 days)"
            value={o.signups_7d}
            icon={<UserPlus className="h-4 w-4" />}
            tone="indigo"
          />
        </div>
      </section>

      <section className="space-y-3">
        <h2 className="text-xs font-semibold tracking-wider text-slate-500 uppercase">Usage</h2>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
          <StatCard
            label="Submissions (today / 7d)"
            value={`${o.submissions_today} / ${o.submissions_7d}`}
            icon={<Activity className="h-4 w-4" />}
          />
          <StatCard
            label="URLs sent / failed (7d)"
            value={`${o.urls_submitted_7d} / ${o.urls_failed_7d}`}
            icon={<Activity className="h-4 w-4" />}
            tone="indigo"
          />
          <StatCard
            label="Indexed (all time)"
            value={`${o.urls_indexed_total}`}
            hint={`${pct}% of ${o.urls_submitted_total} submitted`}
            icon={<CheckCircle2 className="h-4 w-4" />}
            tone="emerald"
          />
          <StatCard
            label="AI checks today"
            value={o.ai_checks_today}
            icon={<Sparkles className="h-4 w-4" />}
            tone="indigo"
          />
          <StatCard
            label="Outstanding credits"
            value={o.credits_outstanding}
            icon={<Coins className="h-4 w-4" />}
            tone="amber"
          />
        </div>
      </section>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <KeyRound className="h-4 w-4 text-indigo-600" />
              <CardTitle>Google service accounts (quota today)</CardTitle>
            </div>
            <CardDescription>Daily Indexing API usage across configured accounts.</CardDescription>
          </CardHeader>
          <CardContent>
            {o.google_accounts.length === 0 ? (
              <div className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50/90 px-4 py-3 text-sm text-amber-900">
                <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
                <span>
                  None configured. Place JSON key files in{" "}
                  <code className="font-mono text-xs">backend/secrets/service_accounts/</code>.
                </span>
              </div>
            ) : (
              <ul className="space-y-3">
                {o.google_accounts.map((a) => {
                  const full = a.used_today >= a.limit;
                  const ratio = a.limit ? Math.min(100, (a.used_today / a.limit) * 100) : 0;
                  return (
                    <li key={a.email} className="rounded-xl border border-slate-200/80 bg-slate-50/60 p-3.5 text-sm">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <code className="truncate font-mono text-xs text-slate-800">{a.email}</code>
                        <span className="text-xs font-medium text-slate-600 tabular-nums">
                          {a.sites} sites · {a.used_today}/{a.limit} used
                        </span>
                      </div>
                      <div className="mt-2 h-2 overflow-hidden rounded-full bg-slate-200">
                        <div
                          className={`h-full rounded-full transition-all ${
                            full ? "bg-rose-500" : "bg-indigo-600"
                          }`}
                          style={{ width: `${ratio}%` }}
                        />
                      </div>
                    </li>
                  );
                })}
              </ul>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex items-center justify-between gap-2">
            <div>
              <CardTitle>Recent sign-ups</CardTitle>
              <CardDescription>Latest accounts registered on the platform.</CardDescription>
            </div>
            <Link
              href="/admin/users"
              className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:underline"
            >
              All users
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </CardHeader>
          <ul className="divide-y divide-slate-100 text-sm">
            {o.recent_signups.map((u) => (
              <li key={u.id} className="flex flex-wrap items-center justify-between gap-2 px-5 py-3 hover:bg-slate-50/70">
                <Link href={`/admin/users/${u.id}`} className="font-medium text-indigo-600 hover:underline">
                  {u.email}
                </Link>
                <div className="flex items-center gap-2.5 text-xs text-slate-500">
                  {!u.email_verified && <Badge tone="warning">Unconfirmed</Badge>}
                  <span>{formatDate(u.created_at)}</span>
                </div>
              </li>
            ))}
          </ul>
        </Card>
      </div>
    </div>
  );
}
