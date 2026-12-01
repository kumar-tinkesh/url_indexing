"use client";

import { Loader2 } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { useAuth } from "@/lib/auth";

export default function AuthGuard({
  children,
  adminOnly = false,
}: {
  children: React.ReactNode;
  adminOnly?: boolean;
}) {
  const { user, loading } = useAuth();
  const router = useRouter();
  const forbidden = adminOnly && user?.role !== "admin";

  useEffect(() => {
    if (loading) return;
    if (!user) router.replace("/login");
    else if (forbidden) router.replace("/dashboard");
  }, [loading, user, forbidden, router]);

  if (loading || !user || forbidden) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center">
        <div className="flex items-center gap-2.5 rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-600 shadow-xs">
          <Loader2 className="h-4 w-4 animate-spin text-indigo-600" />
          <span>Loading workspace…</span>
        </div>
      </div>
    );
  }
  return <>{children}</>;
}
