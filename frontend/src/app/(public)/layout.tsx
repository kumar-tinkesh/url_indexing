"use client";

import { ArrowRight, Radar } from "lucide-react";
import Link from "next/link";

import { useAuth } from "@/lib/auth";

export default function PublicLayout({ children }: { children: React.ReactNode }) {
  const { user } = useAuth();
  return (
    <div className="flex min-h-screen flex-col bg-slate-50">
      <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/85 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3.5 sm:px-6">
          <Link href="/" className="flex items-center gap-2.5">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-indigo-600 to-violet-600 text-white shadow-xs">
              <Radar className="h-4.5 w-4.5" />
            </span>
            <span className="text-base font-bold tracking-tight text-slate-900">IndexPulse</span>
          </Link>

          <nav className="flex items-center gap-2 sm:gap-4 text-sm">
            <Link
              href="/#features"
              className="hidden text-slate-600 transition-colors hover:text-slate-900 sm:inline-block"
            >
              Features
            </Link>
            <Link
              href="/#how-it-works"
              className="hidden text-slate-600 transition-colors hover:text-slate-900 sm:inline-block"
            >
              How it works
            </Link>
            {user ? (
              <Link
                href="/dashboard"
                className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-2 font-medium text-white shadow-xs transition-colors hover:bg-indigo-700"
              >
                Dashboard
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            ) : (
              <>
                <Link
                  href="/login"
                  className="rounded-lg px-3 py-2 font-medium text-slate-700 transition-colors hover:bg-slate-100 hover:text-slate-900"
                >
                  Log in
                </Link>
                <Link
                  href="/signup"
                  className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-2 font-medium text-white shadow-xs transition-colors hover:bg-indigo-700"
                >
                  Get started
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </>
            )}
          </nav>
        </div>
      </header>

      <main className="flex-1">{children}</main>

      <footer className="border-t border-slate-200/80 bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-4 py-6 text-sm text-slate-500 sm:px-6">
          <div className="flex items-center gap-2">
            <span className="font-semibold text-slate-700">IndexPulse</span>
            <span>·</span>
            <span>© {new Date().getFullYear()} URL Indexing</span>
          </div>
          <div className="flex items-center gap-5">
            <Link href="/terms" className="transition-colors hover:text-slate-900">
              Terms
            </Link>
            <Link href="/privacy" className="transition-colors hover:text-slate-900">
              Privacy
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
