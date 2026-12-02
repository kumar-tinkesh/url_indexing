"use client";

import { useState } from "react";

import ActivityFeed from "@/components/activity/ActivityFeed";
import { Card, CardContent } from "@/components/ui/Card";
import PageHeader from "@/components/ui/PageHeader";
import { cn } from "@/lib/cn";
import type { EventLevel } from "@/lib/types";

const FILTERS: { value: EventLevel | undefined; label: string }[] = [
  { value: undefined, label: "All" },
  { value: "success", label: "Done" },
  { value: "action", label: "Needs your action" },
  { value: "warning", label: "Warnings" },
  { value: "error", label: "Errors" },
];

export default function ActivityPage() {
  const [level, setLevel] = useState<EventLevel | undefined>(undefined);

  return (
    <div className="max-w-4xl space-y-6">
      <PageHeader
        title="Activity"
        description="Every update across your sites, newest first: new pages found, submissions, index results. Refreshes every 30 seconds."
      />
      <div className="flex flex-wrap gap-2">
        {FILTERS.map((f) => (
          <button
            key={f.label}
            type="button"
            onClick={() => setLevel(f.value)}
            className={cn(
              "cursor-pointer rounded-lg px-3 py-1.5 text-xs font-medium transition-colors",
              level === f.value
                ? "bg-indigo-600 text-white shadow-2xs"
                : "border border-slate-200 bg-white text-slate-600 hover:bg-slate-50 hover:text-slate-900",
            )}
          >
            {f.label}
          </button>
        ))}
      </div>
      <Card>
        <CardContent>
          <ActivityFeed
            key={level ?? "all"}
            level={level}
            limit={30}
            empty="Nothing here yet. Turn on auto-indexing for a site in My Sites."
          />
        </CardContent>
      </Card>
    </div>
  );
}
