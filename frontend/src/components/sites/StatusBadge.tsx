import { AlertCircle, CheckCircle2 } from "lucide-react";

import Badge from "@/components/ui/Badge";

export default function StatusBadge({ ok, label }: { ok: boolean; label: string }) {
  return (
    <Badge tone={ok ? "success" : "warning"}>
      {ok ? <CheckCircle2 className="h-3 w-3" /> : <AlertCircle className="h-3 w-3" />}
      {label}: {ok ? "Verified" : "Pending"}
    </Badge>
  );
}
