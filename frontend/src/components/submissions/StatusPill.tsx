import Badge, { type BadgeTone } from "@/components/ui/Badge";

const TONES: Record<string, BadgeTone> = {
  queued: "neutral",
  processing: "info",
  pending: "neutral",
  done: "success",
  submitted: "success",
  indexed: "success",
  failed: "danger",
  not_indexed: "warning",
  unknown: "neutral",
};

const LABELS: Record<string, string> = {
  not_indexed: "Not indexed",
  unknown: "Not checked",
  queued: "Queued",
  processing: "Processing",
  pending: "Pending",
  done: "Done",
  submitted: "Submitted",
  indexed: "Indexed",
  failed: "Failed",
};

export default function StatusPill({ status }: { status: string }) {
  return (
    <Badge tone={TONES[status] ?? "neutral"} dot>
      {LABELS[status] ?? status}
    </Badge>
  );
}
