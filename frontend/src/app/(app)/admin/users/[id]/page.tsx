"use client";

import { CheckCircle2, Coins, Globe, UploadCloud, XCircle } from "lucide-react";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import AccountCard from "@/components/admin/AccountCard";
import AuditList from "@/components/admin/AuditList";
import CreditAdjustForm from "@/components/admin/CreditAdjustForm";
import PermissionsCard from "@/components/admin/PermissionsCard";
import TxnTable from "@/components/credits/TxnTable";
import AuthGuard from "@/components/layout/AuthGuard";
import StatusPill from "@/components/submissions/StatusPill";
import Badge from "@/components/ui/Badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import ErrorText from "@/components/ui/ErrorText";
import PageHeader from "@/components/ui/PageHeader";
import StatCard from "@/components/ui/StatCard";
import {
  adminGetUser,
  adminUserAudit,
  adminUserSubmissions,
  adminUserTransactions,
} from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { ENGINE_LABELS, formatDate } from "@/lib/format";
import type { AdminUserDetail, AuditLog, CreditTxn, Submission, User } from "@/lib/types";

export default function AdminUserPage() {
  return (
    <AuthGuard adminOnly>
      <AdminUser />
    </AuthGuard>
  );
}

function AdminUser() {
  const { id } = useParams<{ id: string }>();
  const userId = Number(id);
  const { user: me, refresh: refreshMe } = useAuth();
  const [detail, setDetail] = useState<AdminUserDetail | null>(null);
  const [txns, setTxns] = useState<CreditTxn[]>([]);
  const [audit, setAudit] = useState<AuditLog[]>([]);
  const [subs, setSubs] = useState<Submission[]>([]);
  const [error, setError] = useState<string | null>(null);

  const loadSide = useCallback(() => {
    adminUserTransactions(userId, 10).then((p) => setTxns(p.items)).catch(() => {});
    adminUserAudit(userId, 20).then((p) => setAudit(p.items)).catch(() => {});
  }, [userId]);

  useEffect(() => {
    adminGetUser(userId).then(setDetail).catch((e) => setError(e.message));
    adminUserSubmissions(userId, 10).then((p) => setSubs(p.items)).catch(() => {});
    loadSide();
  }, [userId, loadSide]);

  function onUserChanged(u: User) {
    setDetail((d) => d && { ...d, user: u });
    loadSide();
    if (u.id === me?.id) refreshMe();
  }

  if (error) return <ErrorText message={error} />;
  if (!detail) return <p className="text-sm text-slate-500">Loading user profile…</p>;
  const { user, activity } = detail;

  return (
    <div className="space-y-8">
      <PageHeader
        backHref="/admin/users"
        backLabel="Back to Users"
        title={user.email}
        description={`${user.full_name ?? "No name"} · Joined ${formatDate(user.created_at)}`}
        badge={
          <div className="flex flex-wrap gap-2">
            {!user.is_active && <Badge tone="danger" dot>Blocked</Badge>}
            {user.role === "admin" && <Badge tone="indigo">Admin</Badge>}
          </div>
        }
      />

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-5">
        <StatCard label="Credits" value={user.credits} icon={<Coins className="h-4 w-4" />} tone="indigo" />
        <StatCard
          label="Sites (Google)"
          value={`${activity.sites} (${activity.google_verified_sites})`}
          icon={<Globe className="h-4 w-4" />}
        />
        <StatCard
          label="URLs submitted"
          value={activity.urls_submitted}
          icon={<UploadCloud className="h-4 w-4" />}
        />
        <StatCard label="Failed" value={activity.urls_failed} icon={<XCircle className="h-4 w-4" />} tone="rose" />
        <StatCard
          label="Indexed"
          value={activity.urls_indexed}
          icon={<CheckCircle2 className="h-4 w-4" />}
          tone="emerald"
        />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="space-y-6">
          <AccountCard user={user} isSelf={user.id === me?.id} onSaved={onUserChanged} />
          <PermissionsCard user={user} onSaved={onUserChanged} />
        </div>
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <Coins className="h-4 w-4 text-indigo-600" />
                <CardTitle>Adjust credits</CardTitle>
              </div>
              <CardDescription>
                Current balance: <strong className="font-semibold text-slate-900">{user.credits}</strong>
              </CardDescription>
            </CardHeader>
            <CardContent>
              <CreditAdjustForm key={user.credits} user={user} onDone={onUserChanged} />
            </CardContent>
          </Card>

          <section className="space-y-3">
            <h2 className="text-base font-semibold text-slate-900">Admin changes</h2>
            <AuditList items={audit} />
          </section>
        </div>
      </div>

      <section className="space-y-3">
        <h2 className="text-base font-semibold text-slate-900">Recent credit activity</h2>
        <TxnTable items={txns} />
      </section>

      <section className="space-y-3">
        <h2 className="text-base font-semibold text-slate-900">Recent submissions</h2>
        {subs.length === 0 ? (
          <p className="text-sm text-slate-500">No submissions yet.</p>
        ) : (
          <div className="overflow-x-auto rounded-xl border border-slate-200/80 bg-white shadow-xs">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-100 bg-slate-50/70 text-xs font-semibold tracking-wider text-slate-500 uppercase">
                <tr>
                  <th className="px-4 py-3">Batch</th>
                  <th className="px-4 py-3">Date</th>
                  <th className="px-4 py-3">Engine</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">URLs</th>
                  <th className="px-4 py-3 text-right">Submitted</th>
                  <th className="px-4 py-3 text-right">Indexed</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {subs.map((s) => (
                  <tr key={s.id} className="hover:bg-slate-50/70">
                    <td className="px-4 py-3 font-mono text-xs font-semibold text-slate-700">#{s.id}</td>
                    <td className="px-4 py-3 whitespace-nowrap text-slate-600">{formatDate(s.created_at)}</td>
                    <td className="px-4 py-3 font-medium text-slate-800">{ENGINE_LABELS[s.engine]}</td>
                    <td className="px-4 py-3">
                      <StatusPill status={s.status} />
                    </td>
                    <td className="px-4 py-3 text-right tabular-nums">{s.total_urls}</td>
                    <td className="px-4 py-3 text-right tabular-nums">{s.submitted_count}</td>
                    <td className="px-4 py-3 text-right font-semibold text-indigo-700 tabular-nums">
                      {s.indexed_count}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
