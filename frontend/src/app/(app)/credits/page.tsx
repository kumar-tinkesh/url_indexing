"use client";

import { Coins, Send } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";

import TxnTable from "@/components/credits/TxnTable";
import PageHeader from "@/components/ui/PageHeader";
import Pager from "@/components/ui/Pager";
import { getMyTransactions } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { CreditTxn, Page } from "@/lib/types";

const LIMIT = 20;

export default function CreditsPage() {
  const { user } = useAuth();
  const [offset, setOffset] = useState(0);
  const [page, setPage] = useState<Page<CreditTxn> | null>(null);

  useEffect(() => {
    getMyTransactions(LIMIT, offset).then(setPage).catch(() => {});
  }, [offset]);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Credits"
        description="Track every credit charge, signup bonus, and automatic refund."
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

      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-indigo-200/80 bg-gradient-to-r from-indigo-600 to-violet-600 p-6 text-white shadow-sm">
        <div className="flex items-center gap-4">
          <span className="flex h-12 w-12 items-center justify-center rounded-xl bg-white/15 backdrop-blur-xs">
            <Coins className="h-6 w-6" />
          </span>
          <div>
            <div className="text-xs font-semibold tracking-wider text-indigo-100 uppercase">
              Current balance
            </div>
            <div className="mt-0.5 text-3xl font-bold tracking-tight tabular-nums">
              {user?.credits ?? "—"} <span className="text-base font-medium text-indigo-100">credits</span>
            </div>
          </div>
        </div>
        <p className="max-w-xs text-xs leading-relaxed text-indigo-100">
          Credits for URLs that fail during submission are automatically refunded to your balance.
        </p>
      </div>

      {page && (
        <div>
          <TxnTable items={page.items} />
          <Pager total={page.total} limit={LIMIT} offset={offset} onChange={setOffset} />
        </div>
      )}
    </div>
  );
}
