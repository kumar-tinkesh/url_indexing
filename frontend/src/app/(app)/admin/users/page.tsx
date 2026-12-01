"use client";

import { ArrowRight, Search } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import ServiceAccountPool from "@/components/admin/ServiceAccountPool";
import AuthGuard from "@/components/layout/AuthGuard";
import Badge from "@/components/ui/Badge";
import Input from "@/components/ui/Input";
import PageHeader from "@/components/ui/PageHeader";
import Pager from "@/components/ui/Pager";
import { adminListUsers } from "@/lib/api";
import { formatDate } from "@/lib/format";
import type { Page, User } from "@/lib/types";

const LIMIT = 20;

export default function AdminUsersPage() {
  return (
    <AuthGuard adminOnly>
      <AdminUsers />
    </AuthGuard>
  );
}

function Select({
  value,
  onChange,
  options,
}: {
  value: string;
  onChange: (v: string) => void;
  options: [string, string][];
}) {
  return (
    <select
      value={value}
      onChange={(e) => onChange(e.target.value)}
      className="h-10 rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700 shadow-2xs outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/15"
    >
      {options.map(([v, label]) => (
        <option key={v} value={v}>
          {label}
        </option>
      ))}
    </select>
  );
}

function AdminUsers() {
  const [q, setQ] = useState("");
  const [role, setRole] = useState("");
  const [active, setActive] = useState("");
  const [offset, setOffset] = useState(0);
  const [page, setPage] = useState<Page<User> | null>(null);

  const load = useCallback(() => {
    adminListUsers(q, LIMIT, offset, { role, active }).then(setPage).catch(() => {});
  }, [q, offset, role, active]);

  useEffect(() => {
    const t = setTimeout(load, 250);
    return () => clearTimeout(t);
  }, [load]);

  const filter = (set: (v: string) => void) => (v: string) => {
    set(v);
    setOffset(0);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Users & Service Pool"
        description="Search accounts, manage roles and permissions, and inspect the Google service account pool."
      />

      <ServiceAccountPool />

      <div className="space-y-4">
        <div className="flex flex-wrap items-center gap-3">
          <div className="min-w-64 flex-1 sm:max-w-xs">
            <Input
              placeholder="Search email or name…"
              icon={<Search className="h-4 w-4" />}
              value={q}
              onChange={(e) => filter(setQ)(e.target.value)}
            />
          </div>
          <Select
            value={role}
            onChange={filter(setRole)}
            options={[
              ["", "All roles"],
              ["user", "Users"],
              ["admin", "Admins"],
            ]}
          />
          <Select
            value={active}
            onChange={filter(setActive)}
            options={[
              ["", "Any status"],
              ["true", "Active"],
              ["false", "Blocked"],
            ]}
          />
          {page && (
            <span className="ml-auto text-xs font-medium text-slate-500">
              {page.total} user{page.total === 1 ? "" : "s"} found
            </span>
          )}
        </div>

        <div className="overflow-x-auto rounded-xl border border-slate-200/80 bg-white shadow-xs">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-100 bg-slate-50/70 text-xs font-semibold tracking-wider text-slate-500 uppercase">
              <tr>
                <th className="px-4 py-3">Email</th>
                <th className="px-4 py-3">Name</th>
                <th className="px-4 py-3">Role</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Joined</th>
                <th className="px-4 py-3 text-right">Batch limit</th>
                <th className="px-4 py-3 text-right">Credits</th>
                <th className="px-4 py-3" />
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {page?.items.map((u) => (
                <tr key={u.id} className="transition-colors hover:bg-slate-50/70">
                  <td className="px-4 py-3 font-medium">
                    <Link href={`/admin/users/${u.id}`} className="text-indigo-600 hover:underline">
                      {u.email}
                    </Link>
                  </td>
                  <td className="px-4 py-3 text-slate-600">{u.full_name ?? "—"}</td>
                  <td className="px-4 py-3">
                    <Badge tone={u.role === "admin" ? "indigo" : "neutral"}>{u.role}</Badge>
                  </td>
                  <td className="px-4 py-3">
                    <Badge tone={u.is_active ? "success" : "danger"} dot>
                      {u.is_active ? "Active" : "Blocked"}
                    </Badge>
                  </td>
                  <td className="px-4 py-3 whitespace-nowrap text-xs text-slate-500">
                    {formatDate(u.created_at)}
                  </td>
                  <td className="px-4 py-3 text-right text-slate-700 tabular-nums">
                    {u.max_batch_size}
                  </td>
                  <td className="px-4 py-3 text-right font-semibold text-slate-900 tabular-nums">
                    {u.credits}
                  </td>
                  <td className="px-4 py-3 text-right">
                    <Link
                      href={`/admin/users/${u.id}`}
                      className="inline-flex items-center gap-1 text-xs font-semibold text-slate-600 hover:text-indigo-600"
                    >
                      Manage
                      <ArrowRight className="h-3.5 w-3.5" />
                    </Link>
                  </td>
                </tr>
              ))}
              {page?.items.length === 0 && (
                <tr>
                  <td colSpan={8} className="px-4 py-8 text-center text-sm text-slate-500">
                    No users match your filters.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
        {page && <Pager total={page.total} limit={LIMIT} offset={offset} onChange={setOffset} />}
      </div>
    </div>
  );
}
