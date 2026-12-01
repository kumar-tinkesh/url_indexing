"use client";

import { ExternalLink, Terminal } from "lucide-react";

import CopyField from "@/components/ui/CopyField";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { API_URL } from "@/lib/api";

const examples = (base: string) => [
  {
    title: "Submit URLs",
    code: `curl -X POST ${base}/api/submissions \\
  -H "X-API-Key: YOUR_KEY" \\
  -H "Content-Type: application/json" \\
  -d '{"engine": "google", "urls": ["https://example.com/page-1"]}'`,
    note: 'engine: "google" or "indexnow". Response includes submission.id and any rejected URLs.',
  },
  {
    title: "Submission status (per-URL submit + index status)",
    code: `curl ${base}/api/submissions/SUBMISSION_ID -H "X-API-Key: YOUR_KEY"`,
  },
  {
    title: "Credit balance",
    code: `curl ${base}/api/credits/balance -H "X-API-Key: YOUR_KEY"`,
  },
  {
    title: "List your sites",
    code: `curl ${base}/api/sites -H "X-API-Key: YOUR_KEY"`,
  },
];

export default function ApiDocs() {
  return (
    <Card>
      <CardHeader className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <Terminal className="h-4 w-4 text-indigo-600" />
            <CardTitle>API Quick Reference</CardTitle>
          </div>
          <CardDescription>
            Pass your key in <code className="font-mono text-xs">X-API-Key</code> (or{" "}
            <code className="font-mono text-xs">Authorization: Bearer</code>). Rate limit: 60 req/min per key.
          </CardDescription>
        </div>
        <a
          href={`${API_URL}/docs`}
          target="_blank"
          rel="noreferrer"
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 shadow-2xs hover:bg-slate-50"
        >
          OpenAPI Docs
          <ExternalLink className="h-3.5 w-3.5" />
        </a>
      </CardHeader>

      <CardContent className="space-y-5">
        {examples(API_URL).map((ex) => (
          <div key={ex.title} className="space-y-2">
            <h3 className="text-xs font-semibold tracking-wider text-slate-500 uppercase">
              {ex.title}
            </h3>
            <pre className="overflow-x-auto rounded-xl bg-slate-900 p-4 font-mono text-xs leading-relaxed text-slate-100">
              {ex.code}
            </pre>
            {ex.note && <p className="text-xs text-slate-500">{ex.note}</p>}
            <CopyField value={ex.code} label={ex.title} className="hidden" />
          </div>
        ))}

        <div className="rounded-xl border border-slate-200 bg-slate-50/80 px-4 py-3 text-xs leading-relaxed text-slate-600">
          <strong className="font-semibold text-slate-800">Status codes:</strong> 401 bad/revoked key ·
          402 insufficient credits · 403 permission off or blocked · 422 validation error (see{" "}
          <code className="font-mono">detail.rejected</code>) · 429 rate limit (see{" "}
          <code className="font-mono">Retry-After</code>).
        </div>
      </CardContent>
    </Card>
  );
}
