"use client";

import { useEffect } from "react";

/** Calls `fn` every `ms` while `active` is true (e.g. while a submission is processing). */
export function usePolling(fn: () => void, active: boolean, ms = 3000) {
  useEffect(() => {
    if (!active) return;
    const t = setInterval(fn, ms);
    return () => clearInterval(t);
  }, [fn, active, ms]);
}
