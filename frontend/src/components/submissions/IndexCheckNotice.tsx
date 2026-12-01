import { Info, ShieldAlert } from "lucide-react";

import type { IndexChecker, IndexCheckStatus } from "@/lib/types";

const SOURCE_TEXT: Record<Exclude<IndexChecker, null>, string> = {
  gsc: "Checked with Google Search Console URL Inspection (exact status).",
  gsc_oauth: "Checked with URL Inspection through your connected Search Console (exact status).",
  serper: "Checked with a Google site: search. This can lag behind Search Console.",
  mixed: "Checked with Search Console where the site is verified for Google, otherwise with Google search.",
};

export default function IndexCheckNotice({
  status,
  checker,
}: {
  status: IndexCheckStatus | null;
  checker: IndexChecker;
}) {
  if (!status) return null;
  if (!status.allowed) {
    return <Notice>Index checks are not enabled for your account.</Notice>;
  }
  if (checker === null) {
    return (
      <Notice>
        Index checks are paused for these URLs. Verify the site for Google, connect Search Console
        in the sidebar, or ask an admin to enable search-based checks.
      </Notice>
    );
  }
  return (
    <div className="flex items-start gap-2.5 rounded-xl border border-slate-200/80 bg-white px-4 py-3 text-sm text-slate-600 shadow-2xs">
      <Info className="mt-0.5 h-4 w-4 shrink-0 text-indigo-500" />
      <span>
        {SOURCE_TEXT[checker]} Each URL is automatically re-checked{" "}
        <strong className="font-medium text-slate-800">{status.days.join(", ")}</strong> days after
        submission.
      </span>
    </div>
  );
}

function Notice({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50/90 px-4 py-3 text-sm text-amber-900">
      <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
      <span>{children}</span>
    </div>
  );
}
