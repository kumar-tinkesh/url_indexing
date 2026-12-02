"use client";

import { RefreshCw } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import Timeline from "@/components/activity/Timeline";
import Button from "@/components/ui/Button";
import ErrorText from "@/components/ui/ErrorText";
import { listActivity } from "@/lib/api";
import type { ActivityEvent, EventLevel } from "@/lib/types";
import { usePolling } from "@/lib/usePolling";

const REFRESH_MS = 30_000;

/** Newest-first activity feed that refreshes itself every 30s. */
export default function ActivityFeed({
  siteId,
  level,
  limit = 20,
  pageable = true,
  empty,
}: {
  siteId?: number;
  level?: EventLevel;
  limit?: number;
  pageable?: boolean;
  empty?: string;
}) {
  const [events, setEvents] = useState<ActivityEvent[] | null>(null);
  const [older, setOlder] = useState<ActivityEvent[]>([]);
  const [nextBefore, setNextBefore] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loadingMore, setLoadingMore] = useState(false);

  const load = useCallback(() => {
    listActivity({ siteId, level, limit })
      .then((p) => {
        setEvents(p.items);
        setError(null);
        setNextBefore((cur) => (cur === null ? p.next_before_id : cur));
      })
      .catch((e) => setError(e.message));
  }, [siteId, level, limit]);

  useEffect(() => {
    setOlder([]);
    setNextBefore(null);
    load();
  }, [load]);
  usePolling(load, true, REFRESH_MS);

  async function loadMore() {
    if (!nextBefore) return;
    setLoadingMore(true);
    try {
      const p = await listActivity({ siteId, level, limit, beforeId: nextBefore });
      setOlder((o) => [...o, ...p.items]);
      setNextBefore(p.next_before_id);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoadingMore(false);
    }
  }

  if (events === null) {
    return error ? <ErrorText message={error} /> : <p className="text-sm text-slate-500">Loading activity…</p>;
  }

  const seen = new Set(events.map((e) => e.id));
  const all = [...events, ...older.filter((e) => !seen.has(e.id))];

  return (
    <div className="space-y-2">
      <ErrorText message={error} />
      <Timeline events={all} showUrl empty={empty} />
      <div className="flex items-center justify-between gap-3">
        <span className="inline-flex items-center gap-1.5 text-xs text-slate-400">
          <RefreshCw className="h-3 w-3" />
          Updates automatically
        </span>
        {pageable && nextBefore && (
          <Button variant="secondary" size="sm" onClick={loadMore} loading={loadingMore}>
            Load older
          </Button>
        )}
      </div>
    </div>
  );
}
