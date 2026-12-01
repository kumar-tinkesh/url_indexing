"use client";

import {
  AlertCircle,
  CheckCircle2,
  Coins,
  FileUp,
  Globe,
  Send,
  Sparkles,
  Trash2,
  Zap,
} from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { toast } from "sonner";

import RejectedList from "@/components/submissions/RejectedList";
import Badge from "@/components/ui/Badge";
import Button from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import ErrorText from "@/components/ui/ErrorText";
import PageHeader from "@/components/ui/PageHeader";
import { ApiError, createSubmission, getEngines } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { cn } from "@/lib/cn";
import type { EngineInfo, EngineName, RejectedUrl, SubmissionCreated } from "@/lib/types";

const URL_RE = /https?:\/\/[^\s,;"'<>]+/g;

function splitLines(text: string): string[] {
  return [...new Set(text.split(/\r?\n/).map((l) => l.trim()).filter(Boolean))];
}

export default function SubmitPage() {
  const { user, refresh } = useAuth();
  const router = useRouter();
  const [engines, setEngines] = useState<EngineInfo[]>([]);
  const [engine, setEngine] = useState<EngineName | null>(null);
  const [text, setText] = useState("");
  const [dragOver, setDragOver] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [rejected, setRejected] = useState<RejectedUrl[]>([]);
  const [result, setResult] = useState<SubmissionCreated | null>(null);

  useEffect(() => {
    getEngines()
      .then((list) => {
        setEngines(list);
        setEngine(list.find((e) => e.allowed)?.name ?? null);
      })
      .catch((e) => setError(e.message));
  }, []);

  const urls = useMemo(() => splitLines(text), [text]);
  const selected = engines.find((e) => e.name === engine);
  const maxCost = urls.length * (selected?.cost_per_url ?? 0);
  const overLimit = user ? urls.length > user.max_batch_size : false;
  const insufficientCredits = user ? maxCost > user.credits : false;

  async function importFile(file: File) {
    const found = (await file.text()).match(URL_RE) ?? [];
    if (found.length === 0) {
      setError(`No URLs found in ${file.name}`);
      return;
    }
    setError(null);
    setText((t) => [...splitLines(t), ...found].join("\n"));
    toast.success(`Imported ${found.length} URL${found.length === 1 ? "" : "s"} from ${file.name}`);
  }

  async function onFile(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (file) await importFile(file);
  }

  async function onDrop(e: React.DragEvent) {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files?.[0];
    if (file) await importFile(file);
  }

  async function onSubmit() {
    if (!engine) return;
    setBusy(true);
    setError(null);
    setRejected([]);
    setResult(null);
    try {
      const res = await createSubmission(engine, urls);
      refresh();
      if (res.rejected.length === 0) {
        toast.success(`${res.submission.total_urls} URL(s) queued`);
        router.push(`/history/${res.submission.id}`);
        return;
      }
      setResult(res);
      setText("");
      toast.success(`${res.submission.total_urls} URL(s) queued`);
    } catch (err) {
      setError((err as Error).message);
      if (err instanceof ApiError) setRejected(err.rejected);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Submit URLs"
        description={
          <>
            URLs must belong to a{" "}
            <Link href="/sites" className="font-medium text-indigo-600 hover:underline">
              verified site
            </Link>
            . Credits for failed URLs are refunded automatically.
          </>
        }
      />

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Main Input Column */}
        <div className="space-y-5 lg:col-span-8">
          <Card>
            <CardHeader>
              <CardTitle>1. Choose indexing engine</CardTitle>
              <CardDescription>Select where to send your URLs.</CardDescription>
            </CardHeader>
            <CardContent className="grid gap-3 sm:grid-cols-2">
              {engines.map((e) => {
                const active = engine === e.name;
                return (
                  <button
                    key={e.name}
                    type="button"
                    disabled={!e.allowed}
                    onClick={() => setEngine(e.name)}
                    className={cn(
                      "flex cursor-pointer flex-col items-start rounded-xl border p-4 text-left transition-all",
                      "disabled:cursor-not-allowed disabled:opacity-50",
                      active
                        ? "border-indigo-600 bg-indigo-50/50 ring-2 ring-indigo-600/15"
                        : "border-slate-200 bg-white hover:border-slate-300",
                    )}
                  >
                    <div className="flex w-full items-center justify-between gap-2">
                      <span className="flex items-center gap-2 text-sm font-semibold text-slate-900">
                        {e.name === "google" ? (
                          <Globe className="h-4 w-4 text-indigo-600" />
                        ) : (
                          <Zap className="h-4 w-4 text-amber-600" />
                        )}
                        {e.label}
                      </span>
                      {active && <Badge tone="indigo">Selected</Badge>}
                    </div>
                    <span className="mt-1.5 text-xs text-slate-500">
                      {e.allowed
                        ? `${e.cost_per_url} credit / URL`
                        : "Not enabled for your account"}
                    </span>
                  </button>
                );
              })}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <CardTitle>2. Add URLs</CardTitle>
                <CardDescription>Paste one URL per line or drop a .txt / .csv file.</CardDescription>
              </div>
              <div className="flex items-center gap-2">
                {text && (
                  <button
                    type="button"
                    onClick={() => setText("")}
                    className="inline-flex cursor-pointer items-center gap-1 rounded-lg px-2.5 py-1.5 text-xs font-medium text-slate-500 hover:bg-slate-100 hover:text-rose-600"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Clear
                  </button>
                )}
                <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 shadow-2xs transition-colors hover:bg-slate-50">
                  <FileUp className="h-3.5 w-3.5 text-indigo-600" />
                  Upload .txt / .csv
                  <input
                    type="file"
                    accept=".txt,.csv,text/plain,text/csv"
                    onChange={onFile}
                    className="hidden"
                  />
                </label>
              </div>
            </CardHeader>
            <CardContent className="space-y-3">
              <div
                onDragOver={(e) => {
                  e.preventDefault();
                  setDragOver(true);
                }}
                onDragLeave={() => setDragOver(false)}
                onDrop={onDrop}
                className={cn(
                  "rounded-xl border transition-colors",
                  dragOver ? "border-indigo-500 bg-indigo-50/40" : "border-slate-200 bg-white",
                )}
              >
                <textarea
                  value={text}
                  onChange={(e) => setText(e.target.value)}
                  rows={12}
                  placeholder={"https://example.com/page-1\nhttps://example.com/page-2"}
                  className="w-full resize-y rounded-xl bg-transparent p-3.5 font-mono text-xs leading-6 text-slate-800 outline-none placeholder:text-slate-400 sm:text-sm"
                />
              </div>

              <ErrorText message={error} />
              <RejectedList items={rejected} />

              {result && (
                <div className="space-y-3 pt-1">
                  <div className="flex items-center justify-between gap-3 rounded-xl border border-emerald-200 bg-emerald-50/90 px-4 py-3 text-sm text-emerald-900">
                    <span className="inline-flex items-center gap-2">
                      <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                      <span>
                        <strong>{result.submission.total_urls}</strong> URL(s) queued.
                      </span>
                    </span>
                    <Link
                      href={`/history/${result.submission.id}`}
                      className="font-semibold text-emerald-800 underline"
                    >
                      View progress →
                    </Link>
                  </div>
                  <RejectedList items={result.rejected} />
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Sticky Summary Column */}
        <div className="lg:col-span-4">
          <div className="sticky top-6 space-y-4">
            <Card>
              <CardHeader>
                <CardTitle>Batch summary</CardTitle>
                <CardDescription>Review before queuing.</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <dl className="space-y-2.5 text-sm">
                  <div className="flex items-center justify-between">
                    <dt className="text-slate-500">Engine</dt>
                    <dd className="font-medium text-slate-900">{selected?.label ?? "—"}</dd>
                  </div>
                  <div className="flex items-center justify-between">
                    <dt className="text-slate-500">Unique URLs</dt>
                    <dd
                      className={cn(
                        "font-semibold tabular-nums",
                        overLimit ? "text-rose-600" : "text-slate-900",
                      )}
                    >
                      {urls.length}
                      {user && <span className="font-normal text-slate-400"> / {user.max_batch_size}</span>}
                    </dd>
                  </div>
                  <div className="flex items-center justify-between">
                    <dt className="text-slate-500">Max credits</dt>
                    <dd className="font-semibold text-slate-900 tabular-nums">{maxCost}</dd>
                  </div>
                  <div className="flex items-center justify-between border-t border-slate-100 pt-2.5">
                    <dt className="flex items-center gap-1.5 text-slate-500">
                      <Coins className="h-3.5 w-3.5 text-indigo-600" />
                      Your balance
                    </dt>
                    <dd
                      className={cn(
                        "font-bold tabular-nums",
                        insufficientCredits ? "text-rose-600" : "text-indigo-700",
                      )}
                    >
                      {user?.credits ?? "—"}
                    </dd>
                  </div>
                </dl>

                {overLimit && (
                  <div className="flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
                    <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                    <span>Exceeds your batch limit of {user?.max_batch_size} URLs.</span>
                  </div>
                )}

                {insufficientCredits && !overLimit && (
                  <div className="flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
                    <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                    <span>Not enough credits for this batch.</span>
                  </div>
                )}

                <Button
                  onClick={onSubmit}
                  loading={busy}
                  size="lg"
                  disabled={busy || !engine || urls.length === 0 || overLimit}
                  className="w-full"
                >
                  <Send className="h-4 w-4" />
                  {busy
                    ? "Submitting…"
                    : `Submit ${urls.length || ""} URL${urls.length === 1 ? "" : "s"}`}
                </Button>
              </CardContent>
            </Card>

            <div className="rounded-xl border border-slate-200/80 bg-white p-4 text-xs leading-relaxed text-slate-500 shadow-xs">
              <div className="mb-1 flex items-center gap-1.5 font-semibold text-slate-700">
                <Sparkles className="h-3.5 w-3.5 text-indigo-600" />
                Tip before submitting
              </div>
              Run an{" "}
              <Link href="/ai-check" className="font-medium text-indigo-600 hover:underline">
                AI Page Check
              </Link>{" "}
              on new templates to catch accidental <code className="font-mono">noindex</code> or
              canonical mismatches early.
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
