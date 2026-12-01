import { ArrowLeft, FileText } from "lucide-react";
import Link from "next/link";

export default function LegalPage({
  title,
  updated,
  children,
}: {
  title: string;
  updated: string;
  children: React.ReactNode;
}) {
  return (
    <div className="mx-auto max-w-3xl px-4 py-10 sm:py-14">
      <Link
        href="/"
        className="mb-6 inline-flex items-center gap-1.5 text-sm font-medium text-slate-500 transition-colors hover:text-slate-900"
      >
        <ArrowLeft className="h-4 w-4" />
        Back to home
      </Link>

      <article className="rounded-2xl border border-slate-200/80 bg-white p-6 shadow-xs sm:p-10">
        <div className="mb-6 border-b border-slate-100 pb-6">
          <div className="mb-3 inline-flex items-center gap-1.5 rounded-full border border-indigo-200 bg-indigo-50 px-2.5 py-0.5 text-xs font-medium text-indigo-700">
            <FileText className="h-3.5 w-3.5" />
            Legal
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">{title}</h1>
          <p className="mt-1.5 text-xs text-slate-500">Last updated: {updated}</p>
        </div>

        <div className="mb-6 rounded-xl border border-amber-200 bg-amber-50/80 px-4 py-3 text-xs leading-relaxed text-amber-900">
          Template: replace the bracketed details and have this reviewed by a lawyer before launch.
        </div>

        <div className="space-y-4 text-sm leading-7 text-slate-600 [&_b]:font-semibold [&_b]:text-slate-900 [&_h2]:pt-4 [&_h2]:text-base [&_h2]:font-semibold [&_h2]:text-slate-900 [&_li]:ml-5 [&_li]:list-disc [&_li]:pl-1 [&_ul]:space-y-1.5">
          {children}
        </div>
      </article>
    </div>
  );
}
