import { ArrowDownLeft, ArrowUpRight, ReceiptText } from "lucide-react";

import Badge, { type BadgeTone } from "@/components/ui/Badge";
import EmptyState from "@/components/ui/EmptyState";
import { formatDate, REASON_LABELS } from "@/lib/format";
import type { CreditTxn } from "@/lib/types";

const REASON_TONE: Record<CreditTxn["reason"], BadgeTone> = {
  signup_bonus: "indigo",
  submission: "neutral",
  refund: "success",
  admin_adjust: "info",
  ai_audit: "warning",
};

export default function TxnTable({ items }: { items: CreditTxn[] }) {
  if (items.length === 0) {
    return (
      <EmptyState
        icon={<ReceiptText className="h-5 w-5" />}
        title="No credit transactions yet"
        description="Your credit bonuses, submissions, refunds, and AI check charges will appear here."
      />
    );
  }

  return (
    <div className="overflow-x-auto rounded-xl border border-slate-200/80 bg-white shadow-xs">
      <table className="w-full text-left text-sm">
        <thead className="border-b border-slate-100 bg-slate-50/70 text-xs font-semibold tracking-wider text-slate-500 uppercase">
          <tr>
            <th className="px-4 py-3">Date</th>
            <th className="px-4 py-3">Reason</th>
            <th className="px-4 py-3">Note</th>
            <th className="px-4 py-3 text-right">Change</th>
            <th className="px-4 py-3 text-right">Balance</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {items.map((t) => {
            const positive = t.amount >= 0;
            return (
              <tr key={t.id} className="transition-colors hover:bg-slate-50/70">
                <td className="px-4 py-3 whitespace-nowrap text-slate-600">{formatDate(t.created_at)}</td>
                <td className="px-4 py-3">
                  <Badge tone={REASON_TONE[t.reason] ?? "neutral"}>
                    {REASON_LABELS[t.reason] ?? t.reason}
                  </Badge>
                </td>
                <td className="max-w-xs truncate px-4 py-3 text-slate-500">{t.note ?? "—"}</td>
                <td className="px-4 py-3 text-right font-semibold tabular-nums">
                  <span
                    className={`inline-flex items-center justify-end gap-1 ${
                      positive ? "text-emerald-700" : "text-rose-700"
                    }`}
                  >
                    {positive ? (
                      <ArrowDownLeft className="h-3.5 w-3.5" />
                    ) : (
                      <ArrowUpRight className="h-3.5 w-3.5" />
                    )}
                    {positive ? `+${t.amount}` : t.amount}
                  </span>
                </td>
                <td className="px-4 py-3 text-right font-medium text-slate-900 tabular-nums">
                  {t.balance_after}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
