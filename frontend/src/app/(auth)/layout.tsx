import { Radar } from "lucide-react";
import Link from "next/link";

export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="bg-grid-slate relative flex min-h-screen flex-col items-center justify-center bg-slate-50 px-4 py-12">
      <div className="w-full max-w-md">
        <Link href="/" className="mb-7 flex items-center justify-center gap-2.5">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-600 to-violet-600 text-white shadow-sm">
            <Radar className="h-5 w-5" />
          </span>
          <span className="text-xl font-bold tracking-tight text-slate-900">IndexPulse</span>
        </Link>

        <div className="rounded-2xl border border-slate-200/90 bg-white p-6 shadow-lg shadow-slate-200/50 sm:p-8">
          {children}
        </div>
      </div>
    </div>
  );
}
