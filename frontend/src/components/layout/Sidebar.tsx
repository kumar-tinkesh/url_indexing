"use client";

import {
  Activity,
  Coins,
  Globe,
  History,
  KeyRound,
  LayoutDashboard,
  Link2,
  LogOut,
  Menu,
  Radar,
  Send,
  Settings,
  ShieldCheck,
  Sparkles,
  Users,
  X,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

import { useAuth } from "@/lib/auth";
import { cn } from "@/lib/cn";
import { NAV_ITEMS, type NavGroup } from "@/lib/nav";

const ICONS: Record<string, React.ReactNode> = {
  "/dashboard": <LayoutDashboard className="h-4 w-4" />,
  "/submit": <Send className="h-4 w-4" />,
  "/history": <History className="h-4 w-4" />,
  "/activity": <Activity className="h-4 w-4" />,
  "/sites": <Globe className="h-4 w-4" />,
  "/ai-check": <Sparkles className="h-4 w-4" />,
  "/integrations": <Link2 className="h-4 w-4" />,
  "/credits": <Coins className="h-4 w-4" />,
  "/api-keys": <KeyRound className="h-4 w-4" />,
  "/settings": <Settings className="h-4 w-4" />,
  "/admin": <ShieldCheck className="h-4 w-4" />,
  "/admin/users": <Users className="h-4 w-4" />,
};

const GROUP_LABELS: Record<NavGroup, string> = {
  core: "Workspace",
  tools: "Tools & Account",
  admin: "Administration",
};

function isActive(pathname: string, href: string) {
  return href === "/admin"
    ? pathname === "/admin"
    : pathname === href || pathname.startsWith(href + "/");
}

function BrandMark() {
  return (
    <Link href="/dashboard" className="flex items-center gap-2.5">
      <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-indigo-600 to-violet-600 text-white shadow-xs">
        <Radar className="h-4.5 w-4.5" />
      </span>
      <span className="text-base font-bold tracking-tight text-slate-900">IndexPulse</span>
    </Link>
  );
}

function NavContent({ onNavigate }: { onNavigate?: () => void }) {
  const { user, logout } = useAuth();
  const pathname = usePathname();
  const items = NAV_ITEMS.filter((i) => i.ready && (!i.adminOnly || user?.role === "admin"));
  const groups: NavGroup[] = user?.role === "admin" ? ["core", "tools", "admin"] : ["core", "tools"];

  return (
    <div className="flex flex-1 flex-col justify-between gap-6 overflow-y-auto">
      <nav className="space-y-5">
        {groups.map((group) => {
          const groupItems = items.filter((i) => i.group === group);
          if (groupItems.length === 0) return null;
          return (
            <div key={group}>
              <div className="mb-1.5 px-2.5 text-[11px] font-semibold tracking-wider text-slate-400 uppercase">
                {GROUP_LABELS[group]}
              </div>
              <div className="space-y-0.5">
                {groupItems.map((item) => {
                  const active = isActive(pathname, item.href);
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      onClick={onNavigate}
                      className={cn(
                        "flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm font-medium transition-colors",
                        active
                          ? "bg-indigo-50 text-indigo-700"
                          : "text-slate-600 hover:bg-slate-100/80 hover:text-slate-900",
                      )}
                    >
                      <span className={active ? "text-indigo-600" : "text-slate-400"}>
                        {ICONS[item.href]}
                      </span>
                      <span className="truncate">{item.label}</span>
                    </Link>
                  );
                })}
              </div>
            </div>
          );
        })}
      </nav>

      {user && (
        <div className="space-y-3 border-t border-slate-100 pt-4">
          <Link
            href="/credits"
            onClick={onNavigate}
            className="flex items-center justify-between rounded-xl border border-indigo-100 bg-indigo-50/60 px-3 py-2.5 transition-colors hover:bg-indigo-50"
          >
            <div className="flex items-center gap-2 text-xs font-medium text-indigo-900">
              <Coins className="h-4 w-4 text-indigo-600" />
              <span>Credits</span>
            </div>
            <span className="rounded-md bg-white px-2 py-0.5 text-xs font-bold text-indigo-700 shadow-2xs tabular-nums">
              {user.credits}
            </span>
          </Link>

          <div className="flex items-center justify-between gap-2 px-1">
            <div className="min-w-0">
              <div className="truncate text-sm font-semibold text-slate-900">
                {user.full_name || user.email}
              </div>
              <div className="truncate text-xs text-slate-500">
                {user.full_name ? user.email : user.role}
              </div>
            </div>
            <button
              onClick={() => logout()}
              title="Log out"
              aria-label="Log out"
              className="flex h-8 w-8 shrink-0 cursor-pointer items-center justify-center rounded-lg text-slate-400 transition-colors hover:bg-slate-100 hover:text-rose-600"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

export default function Sidebar() {
  const [open, setOpen] = useState(false);
  const pathname = usePathname();
  useEffect(() => setOpen(false), [pathname]);

  return (
    <>
      {/* Mobile top bar */}
      <div className="sticky top-0 z-30 flex items-center justify-between border-b border-slate-200/80 bg-white/95 px-4 py-3 backdrop-blur-sm md:hidden">
        <BrandMark />
        <button
          onClick={() => setOpen(true)}
          aria-label="Open menu"
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 shadow-2xs"
        >
          <Menu className="h-4 w-4" />
          Menu
        </button>
      </div>

      {/* Mobile drawer */}
      {open && (
        <div className="fixed inset-0 z-50 md:hidden">
          <div className="absolute inset-0 bg-slate-900/40 backdrop-blur-xs" onClick={() => setOpen(false)} />
          <aside className="absolute inset-y-0 left-0 flex w-72 flex-col bg-white p-4 shadow-2xl">
            <div className="mb-6 flex items-center justify-between">
              <BrandMark />
              <button
                onClick={() => setOpen(false)}
                aria-label="Close menu"
                className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <NavContent onNavigate={() => setOpen(false)} />
          </aside>
        </div>
      )}

      {/* Desktop sidebar */}
      <aside className="sticky top-0 hidden h-screen w-64 shrink-0 flex-col border-r border-slate-200/80 bg-white px-4 py-5 md:flex">
        <div className="mb-6 px-1">
          <BrandMark />
        </div>
        <NavContent />
      </aside>
    </>
  );
}
