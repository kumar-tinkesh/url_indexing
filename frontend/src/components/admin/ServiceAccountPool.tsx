"use client";

import { KeyRound, ShieldAlert } from "lucide-react";
import { useEffect, useState } from "react";

import Badge from "@/components/ui/Badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { adminServiceAccounts } from "@/lib/api";
import type { ServiceAccountInfo } from "@/lib/types";

export default function ServiceAccountPool() {
  const [pool, setPool] = useState<ServiceAccountInfo[] | null>(null);

  useEffect(() => {
    adminServiceAccounts().then(setPool).catch(() => setPool([]));
  }, []);

  if (pool === null) return null;

  return (
    <Card>
      <CardHeader className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <KeyRound className="h-4 w-4 text-indigo-600" />
          <CardTitle>Google service accounts ({pool.length})</CardTitle>
        </div>
        <CardDescription>Assigned automatically when users verify sites for Google.</CardDescription>
      </CardHeader>
      <CardContent>
        {pool.length === 0 ? (
          <div className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50/90 px-4 py-3 text-sm text-amber-900">
            <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
            <span>
              None configured. Put service-account JSON key files in{" "}
              <code className="font-mono text-xs">backend/secrets/service_accounts/</code>. Until
              then, users cannot verify Google properties.
            </span>
          </div>
        ) : (
          <ul className="divide-y divide-slate-100 rounded-xl border border-slate-200/80 text-sm">
            {pool.map((sa) => (
              <li key={sa.email} className="flex items-center justify-between gap-4 px-4 py-2.5">
                <code className="truncate font-mono text-xs text-slate-800">{sa.email}</code>
                <Badge tone="neutral">{sa.sites} sites</Badge>
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
