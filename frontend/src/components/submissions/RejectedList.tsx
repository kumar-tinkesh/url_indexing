import { AlertTriangle } from "lucide-react";

import type { RejectedUrl } from "@/lib/types";

export default function RejectedList({ items }: { items: RejectedUrl[] }) {
  if (items.length === 0) return null;
  return (
    <div className="rounded-xl border border-amber-200 bg-amber-50/80 p-4">
      <div className="mb-2.5 flex items-center gap-2 text-sm font-semibold text-amber-950">
        <AlertTriangle className="h-4 w-4 shrink-0 text-amber-600" />
        <span>
          {items.length} URL{items.length > 1 ? "s" : ""} skipped (not charged)
        </span>
      </div>
      <ul className="max-h-60 divide-y divide-amber-200/60 overflow-y-auto rounded-lg border border-amber-200/70 bg-white/80 text-xs">
        {items.map((r, i) => (
          <li key={i} className="flex flex-col gap-1 px-3 py-2 sm:flex-row sm:items-center sm:justify-between sm:gap-4">
            <code className="truncate font-mono text-amber-950">{r.url}</code>
            <span className="shrink-0 font-medium text-amber-800">{r.reason}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
