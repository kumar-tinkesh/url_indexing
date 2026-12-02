"use client";

import {
  ArrowRight,
  CheckCircle2,
  Coins,
  Globe,
  RotateCcw,
  Send,
  Sparkles,
  UploadCloud,
} from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";

import ActivityFeed from "@/components/activity/ActivityFeed";
import TxnTable from "@/components/credits/TxnTable";
import { Card, CardContent } from "@/components/ui/Card";
import PageHeader from "@/components/ui/PageHeader";
import StatCard from "@/components/ui/StatCard";
import { getMyTransactions, getStats } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { CreditTxn, Stats } from "@/lib/types";

export default function DashboardPage() {
  const { user, refresh } = useAuth();
  const [recent, setRecent] = useState<CreditTxn[]>([]);
  const [stats, setStats] = useState<Stats | null>(null);

  useEffect(() => {
    refresh();
    getMyTransactions(5).then((p) => setRecent(p.items)).catch(() => {});
    getStats().then(setStats).catch(() => {});
  }, [refresh]);

  const indexedRate =
    stats && stats.submitted > 0 ? Math.round((stats.indexed / stats.submitted) * 100) : null;

  return (
    <div className="space-y-8">
      <PageHeader
        title={`Welcome back${user?.full_name ? `, ${user.full_name.split(" ")[0]}` : ""}`}
        description="Track your indexing performance, credit balance, and recent activity."
        actions={
          <Link
            href="/submit"
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white shadow-xs transition-colors hover:bg-indigo-700"
          >
            <Send className="h-4 w-4" />
            Submit URLs
          </Link>
        }
      />

      {/* KPI Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          label="Credits available"
          value={user?.credits ?? "—"}
          icon={<Coins className="h-4 w-4" />}
          tone="indigo"
          hint="Auto-refunded on failed URLs"
        />
        <StatCard
          label="URLs submitted"
          value={stats?.submitted ?? "—"}
          icon={<UploadCloud className="h-4 w-4" />}
          tone="default"
          hint={stats ? `${stats.total_urls} total queued` : undefined}
        />
        <StatCard
          label="Failed (refunded)"
          value={stats?.failed ?? "—"}
          icon={<RotateCcw className="h-4 w-4" />}
          tone="rose"
        />
        <StatCard
          label="Indexed"
          value={stats?.indexed ?? "—"}
          icon={<CheckCircle2 className="h-4 w-4" />}
          tone="emerald"
          hint={indexedRate !== null ? `${indexedRate}% of submitted URLs` : "Checked at 1, 3 & 7 days"}
        />
      </div>

      {/* Quick Actions */}
      <div className="grid gap-4 md:grid-cols-3">
        <Link
          href="/submit"
          className="group flex items-start justify-between rounded-xl border border-slate-200/80 bg-white p-4 shadow-xs transition-all hover:border-indigo-300 hover:shadow-sm"
        >
          <div className="flex items-start gap-3">
            <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600">
              <Send className="h-4 w-4" />
            </span>
            <div>
              <div className="text-sm font-semibold text-slate-900">Submit URL batch</div>
              <p className="mt-0.5 text-xs text-slate-500">Send links to Google or IndexNow</p>
            </div>
          </div>
          <ArrowRight className="h-4 w-4 text-slate-400 transition-transform group-hover:translate-x-0.5 group-hover:text-indigo-600" />
        </Link>

        <Link
          href="/sites"
          className="group flex items-start justify-between rounded-xl border border-slate-200/80 bg-white p-4 shadow-xs transition-all hover:border-indigo-300 hover:shadow-sm"
        >
          <div className="flex items-start gap-3">
            <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-emerald-50 text-emerald-600">
              <Globe className="h-4 w-4" />
            </span>
            <div>
              <div className="text-sm font-semibold text-slate-900">Manage sites</div>
              <p className="mt-0.5 text-xs text-slate-500">Verify domains &amp; submit sitemaps</p>
            </div>
          </div>
          <ArrowRight className="h-4 w-4 text-slate-400 transition-transform group-hover:translate-x-0.5 group-hover:text-indigo-600" />
        </Link>

        <Link
          href="/ai-check"
          className="group flex items-start justify-between rounded-xl border border-slate-200/80 bg-white p-4 shadow-xs transition-all hover:border-indigo-300 hover:shadow-sm"
        >
          <div className="flex items-start gap-3">
            <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-violet-50 text-violet-600">
              <Sparkles className="h-4 w-4" />
            </span>
            <div>
              <div className="text-sm font-semibold text-slate-900">AI Page Check</div>
              <p className="mt-0.5 text-xs text-slate-500">Audit crawl &amp; indexing blockers</p>
            </div>
          </div>
          <ArrowRight className="h-4 w-4 text-slate-400 transition-transform group-hover:translate-x-0.5 group-hover:text-indigo-600" />
        </Link>
      </div>

      {/* Live activity: sitemap syncs, submissions, index checks */}
      <div>
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-base font-semibold text-slate-900">Latest updates</h2>
          <Link
            href="/activity"
            className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:text-indigo-700 hover:underline"
          >
            View all
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
        <Card>
          <CardContent>
            <ActivityFeed
              limit={8}
              pageable={false}
              empty="No updates yet. Turn on auto-indexing for a site, or submit URLs."
            />
          </CardContent>
        </Card>
      </div>

      {/* Recent Activity */}
      <div>
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-base font-semibold text-slate-900">Recent credit activity</h2>
          <Link
            href="/credits"
            className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:text-indigo-700 hover:underline"
          >
            View all
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
        <TxnTable items={recent} />
      </div>
    </div>
  );
}
