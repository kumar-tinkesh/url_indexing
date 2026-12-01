import { ClipboardList } from "lucide-react";

import EmptyState from "@/components/ui/EmptyState";
import { formatDate } from "@/lib/format";
import type { AuditLog } from "@/lib/types";

const show = (v: unknown) => (typeof v === "boolean" ? (v ? "on" : "off") : String(v));
const field = (k: string) => k.replace("permissions.", "permission: ").replaceAll("_", " ");

export default function AuditList({ items }: { items: AuditLog[] }) {
  if (items.length === 0) {
    return (
      <EmptyState
        icon={<ClipboardList className="h-5 w-5" />}
        title="No admin changes yet"
        description="Permission, role, and account changes will be logged here."
      />
    );
  }

  return (
    <ul className="space-y-2.5 text-sm">
      {items.map((a) => (
        <li key={a.id} className="rounded-xl border border-slate-200/80 bg-white p-3.5 shadow-2xs">
          <div className="mb-1.5 text-xs text-slate-500">
            {formatDate(a.created_at)} · by{" "}
            <span className="font-medium text-slate-700">{a.admin_email ?? "deleted admin"}</span>
          </div>
          <ul className="space-y-1 text-xs">
            {Object.entries(a.changes).map(([k, [from, to]]) => (
              <li key={k} className="text-slate-700">
                <span className="font-medium text-slate-500">{field(k)}:</span>{" "}
                <span className="text-slate-500">{show(from)}</span> →{" "}
                <strong className="font-semibold text-slate-900">{show(to)}</strong>
              </li>
            ))}
          </ul>
        </li>
      ))}
    </ul>
  );
}
