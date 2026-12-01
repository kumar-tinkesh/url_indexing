import {
  ArrowRight,
  CheckCircle2,
  Coins,
  FileSpreadsheet,
  Globe,
  Info,
  KeyRound,
  Radar,
  SearchCheck,
  Sparkles,
  Zap,
} from "lucide-react";
import Link from "next/link";

const FEATURES = [
  {
    icon: <Zap className="h-5 w-5" />,
    tone: "bg-indigo-50 text-indigo-600",
    title: "Notify Google and Bing",
    text: "Send new and updated pages to the Google Indexing API and IndexNow (Bing, Yandex) in bulk, from a list or CSV.",
  },
  {
    icon: <SearchCheck className="h-5 w-5" />,
    tone: "bg-emerald-50 text-emerald-600",
    title: "Know what really happened",
    text: "We re-check each URL after 1, 3 and 7 days using Search Console URL Inspection so you see the real index status.",
  },
  {
    icon: <Sparkles className="h-5 w-5" />,
    tone: "bg-violet-50 text-violet-600",
    title: "Find out why a page isn't indexed",
    text: "Our AI page check inspects noindex, robots.txt, canonicals, redirects, and thin content, then tells you how to fix it.",
  },
  {
    icon: <Coins className="h-5 w-5" />,
    tone: "bg-amber-50 text-amber-600",
    title: "Only pay for what went through",
    text: "Credits are charged per URL and automatically refunded if a submission fails on our side.",
  },
  {
    icon: <Globe className="h-5 w-5" />,
    tone: "bg-sky-50 text-sky-600",
    title: "Sitemaps and Search Console",
    text: "Connect Search Console via OAuth to submit sitemaps and inspect URLs across every property you own.",
  },
  {
    icon: <KeyRound className="h-5 w-5" />,
    tone: "bg-rose-50 text-rose-600",
    title: "API for your tools",
    text: "Submit URLs and poll indexing status from your own scripts, CI pipelines, or CMS using scoped API keys.",
  },
];

const STEPS = [
  {
    step: "01",
    title: "Verify your site",
    text: "Add your domain and verify ownership with Google Search Console or an IndexNow key file.",
  },
  {
    step: "02",
    title: "Submit URLs in bulk",
    text: "Paste URLs or drop a CSV file. Choose Google Indexing API or IndexNow and queue your batch.",
  },
  {
    step: "03",
    title: "Track & fix with AI",
    text: "Watch live submission progress, automatic 1/3/7-day index checks, and AI diagnostics for unindexed pages.",
  },
];

export default function LandingPage() {
  return (
    <div>
      {/* Hero */}
      <section className="relative overflow-hidden border-b border-slate-200/80 bg-white">
        <div className="bg-grid-slate pointer-events-none absolute inset-0 [mask-image:radial-gradient(ellipse_at_top,black,transparent_75%)]" />
        <div className="relative mx-auto max-w-6xl px-4 py-16 sm:px-6 sm:py-24">
          <div className="grid items-center gap-12 lg:grid-cols-12">
            <div className="lg:col-span-7">
              <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-indigo-200 bg-indigo-50/80 px-3 py-1 text-xs font-semibold text-indigo-700">
                <Radar className="h-3.5 w-3.5" />
                Google Indexing API · IndexNow · AI Diagnostics
              </div>
              <h1 className="text-4xl font-extrabold tracking-tight text-slate-900 sm:text-5xl sm:leading-[1.1]">
                Get your pages discovered faster, and know when they&apos;re{" "}
                <span className="bg-gradient-to-r from-indigo-600 to-violet-600 bg-clip-text text-transparent">
                  actually indexed.
                </span>
              </h1>
              <p className="mt-5 max-w-2xl text-base leading-relaxed text-slate-600 sm:text-lg">
                Submit URLs to Google and Bing in bulk, track real Search Console index status over
                time, and get clear AI fixes whenever a page refuses to index.
              </p>
              <div className="mt-8 flex flex-wrap items-center gap-3">
                <Link
                  href="/signup"
                  className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-3 text-sm font-semibold text-white shadow-sm transition-all hover:bg-indigo-700"
                >
                  Create free account
                  <ArrowRight className="h-4 w-4" />
                </Link>
                <Link
                  href="/login"
                  className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-5 py-3 text-sm font-semibold text-slate-700 shadow-2xs transition-colors hover:bg-slate-50 hover:text-slate-900"
                >
                  Log in
                </Link>
              </div>
              <div className="mt-6 flex flex-wrap items-center gap-x-6 gap-y-2 text-xs font-medium text-slate-500">
                <span className="inline-flex items-center gap-1.5">
                  <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                  Free credits on email confirmation
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                  Automatic refund on failed URLs
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                  CSV export &amp; REST API
                </span>
              </div>
            </div>

            {/* Live Pipeline Preview Card */}
            <div className="lg:col-span-5">
              <div className="rounded-2xl border border-slate-200/90 bg-white p-5 shadow-xl shadow-slate-200/60">
                <div className="mb-4 flex items-center justify-between border-b border-slate-100 pb-3">
                  <div className="flex items-center gap-2">
                    <span className="h-2.5 w-2.5 rounded-full bg-emerald-500" />
                    <span className="text-xs font-semibold text-slate-700">Batch #142 · Google Indexing</span>
                  </div>
                  <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-700">
                    94% Indexed
                  </span>
                </div>
                <div className="space-y-2.5 font-mono text-xs">
                  <div className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50/80 px-3 py-2.5">
                    <span className="truncate text-slate-700">/blog/nextjs-seo-guide</span>
                    <span className="ml-2 shrink-0 rounded-full bg-emerald-100 px-2 py-0.5 font-sans text-[11px] font-semibold text-emerald-800">
                      Indexed
                    </span>
                  </div>
                  <div className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50/80 px-3 py-2.5">
                    <span className="truncate text-slate-700">/pricing/enterprise</span>
                    <span className="ml-2 shrink-0 rounded-full bg-emerald-100 px-2 py-0.5 font-sans text-[11px] font-semibold text-emerald-800">
                      Indexed
                    </span>
                  </div>
                  <div className="rounded-lg border border-amber-200 bg-amber-50/60 p-3">
                    <div className="flex items-center justify-between">
                      <span className="truncate text-slate-800">/docs/legacy-v1</span>
                      <span className="ml-2 shrink-0 rounded-full bg-amber-100 px-2 py-0.5 font-sans text-[11px] font-semibold text-amber-800">
                        Not indexed
                      </span>
                    </div>
                    <div className="mt-2 flex items-start gap-2 font-sans text-xs text-amber-900">
                      <Sparkles className="mt-0.5 h-3.5 w-3.5 shrink-0 text-violet-600" />
                      <span>
                        <strong>AI Diagnosis:</strong> Canonical points to{" "}
                        <code className="rounded bg-amber-100/80 px-1">/docs/v2</code>. Update canonical or
                        submit target URL.
                      </span>
                    </div>
                  </div>
                </div>
                <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3 text-xs text-slate-500">
                  <span className="inline-flex items-center gap-1.5">
                    <FileSpreadsheet className="h-3.5 w-3.5" />
                    CSV &amp; bulk paste
                  </span>
                  <span>Re-checked at 1d, 3d, 7d</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* How it works */}
      <section id="how-it-works" className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
        <div className="mb-10 max-w-2xl">
          <p className="text-xs font-bold tracking-wider text-indigo-600 uppercase">Workflow</p>
          <h2 className="mt-1.5 text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
            From URL list to verified index status in three steps
          </h2>
        </div>
        <div className="grid gap-5 md:grid-cols-3">
          {STEPS.map((s) => (
            <div
              key={s.step}
              className="rounded-2xl border border-slate-200/80 bg-white p-6 shadow-xs"
            >
              <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-50 font-mono text-xs font-bold text-indigo-700">
                {s.step}
              </span>
              <h3 className="mt-4 text-base font-semibold text-slate-900">{s.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">{s.text}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Features */}
      <section id="features" className="mx-auto max-w-6xl px-4 pb-16 sm:px-6">
        <div className="mb-10 max-w-2xl">
          <p className="text-xs font-bold tracking-wider text-indigo-600 uppercase">Capabilities</p>
          <h2 className="mt-1.5 text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
            Everything built for reliable indexing
          </h2>
        </div>
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map((f) => (
            <div
              key={f.title}
              className="rounded-2xl border border-slate-200/80 bg-white p-6 shadow-xs transition-all hover:border-slate-300 hover:shadow-sm"
            >
              <div className={`mb-4 flex h-10 w-10 items-center justify-center rounded-xl ${f.tone}`}>
                {f.icon}
              </div>
              <h3 className="text-base font-semibold text-slate-900">{f.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">{f.text}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Transparency / Policy Note */}
      <section className="mx-auto max-w-6xl px-4 pb-16 sm:px-6">
        <div className="flex flex-col gap-3 rounded-2xl border border-slate-200/80 bg-white p-6 shadow-xs sm:flex-row sm:items-start">
          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-slate-100 text-slate-600">
            <Info className="h-4.5 w-4.5" />
          </span>
          <div>
            <h2 className="text-sm font-semibold text-slate-900">Good to know</h2>
            <p className="mt-1 text-sm leading-relaxed text-slate-600">
              Submitting a URL asks search engines to crawl it; it does not guarantee indexing or
              rankings. Search engines decide what to index based on page quality and their own
              policies. You can only submit URLs for websites you have verified that you own.
            </p>
          </div>
        </div>
      </section>
    </div>
  );
}
