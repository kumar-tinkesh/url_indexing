"use client";

import { CheckCircle2, KeyRound, Plus, ShieldAlert, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import { toast } from "sonner";

import ApiDocs from "@/components/apikeys/ApiDocs";
import Badge from "@/components/ui/Badge";
import Button from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import CopyField from "@/components/ui/CopyField";
import EmptyState from "@/components/ui/EmptyState";
import ErrorText from "@/components/ui/ErrorText";
import Input from "@/components/ui/Input";
import PageHeader from "@/components/ui/PageHeader";
import { createApiKey, listApiKeys, revokeApiKey } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { formatDate } from "@/lib/format";
import type { ApiKey, ApiKeyCreated } from "@/lib/types";

export default function ApiKeysPage() {
  const { user } = useAuth();
  const allowed = user?.role === "admin" || !!user?.permissions.api_access;
  const [keys, setKeys] = useState<ApiKey[]>([]);
  const [name, setName] = useState("");
  const [created, setCreated] = useState<ApiKeyCreated | null>(null);
  const [confirmId, setConfirmId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    listApiKeys().then(setKeys).catch((e) => setError(e.message));
  }, []);

  async function onCreate(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const k = await createApiKey(name);
      setCreated(k);
      setName("");
      setKeys(await listApiKeys());
      toast.success(`API key "${k.name}" created`);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function onRevoke(id: number) {
    setError(null);
    try {
      const k = await revokeApiKey(id);
      setKeys((cur) => cur.map((x) => (x.id === k.id ? k : x)));
      setConfirmId(null);
      if (created?.id === id) setCreated(null);
      toast.success("API key revoked");
    } catch (err) {
      setError((err as Error).message);
    }
  }

  return (
    <div className="max-w-4xl space-y-6">
      <PageHeader
        title="API Keys"
        description="Submit URLs and read indexing results programmatically from your scripts, CMS, or CI."
      />

      {!allowed ? (
        <div className="flex items-center gap-2.5 rounded-xl border border-amber-200 bg-amber-50/90 px-4 py-3 text-sm text-amber-900">
          <ShieldAlert className="h-4 w-4 shrink-0 text-amber-600" />
          <span>API access is not enabled for your account. Ask an admin to enable it.</span>
        </div>
      ) : (
        <Card>
          <CardHeader>
            <CardTitle>Create new API key</CardTitle>
            <CardDescription>Give your key a descriptive label so you know where it&apos;s used.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <form onSubmit={onCreate} className="flex flex-wrap gap-2.5">
              <div className="min-w-64 flex-1 sm:max-w-sm">
                <Input
                  placeholder="Key name, e.g. WordPress Production"
                  icon={<KeyRound className="h-4 w-4" />}
                  required
                  maxLength={100}
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                />
              </div>
              <Button type="submit" loading={busy}>
                <Plus className="h-4 w-4" />
                {busy ? "Creating…" : "Create key"}
              </Button>
            </form>

            {created && (
              <div className="space-y-3 rounded-xl border border-emerald-200 bg-emerald-50/80 p-4">
                <div className="flex items-center gap-2 text-sm font-semibold text-emerald-950">
                  <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                  <span>
                    Key &quot;{created.name}&quot; created — copy it now, it won&apos;t be shown again.
                  </span>
                </div>
                <CopyField value={created.key} label="API Key" />
                <button
                  type="button"
                  onClick={() => setCreated(null)}
                  className="cursor-pointer text-xs font-medium text-emerald-800 hover:underline"
                >
                  I&apos;ve saved this key securely
                </button>
              </div>
            )}

            <ErrorText message={error} />
          </CardContent>
        </Card>
      )}

      {keys.length === 0 ? (
        allowed && (
          <EmptyState
            icon={<KeyRound className="h-5 w-5" />}
            title="No API keys yet"
            description="Create a key above to integrate URL submissions into your scripts or CMS."
          />
        )
      ) : (
        <div className="overflow-x-auto rounded-xl border border-slate-200/80 bg-white shadow-xs">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-100 bg-slate-50/70 text-xs font-semibold tracking-wider text-slate-500 uppercase">
              <tr>
                <th className="px-4 py-3">Name</th>
                <th className="px-4 py-3">Prefix</th>
                <th className="px-4 py-3">Created</th>
                <th className="px-4 py-3">Last used</th>
                <th className="px-4 py-3 text-right">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {keys.map((k) => (
                <tr key={k.id} className={k.revoked ? "bg-slate-50/50 text-slate-400" : "hover:bg-slate-50/70"}>
                  <td className="px-4 py-3 font-medium text-slate-900">{k.name}</td>
                  <td className="px-4 py-3">
                    <code className="rounded bg-slate-100 px-2 py-0.5 font-mono text-xs text-slate-700">
                      {k.key_prefix}…
                    </code>
                  </td>
                  <td className="px-4 py-3 whitespace-nowrap text-xs text-slate-600">
                    {formatDate(k.created_at)}
                  </td>
                  <td className="px-4 py-3 whitespace-nowrap text-xs text-slate-600">
                    {k.last_used_at ? formatDate(k.last_used_at) : "Never"}
                  </td>
                  <td className="px-4 py-3 text-right whitespace-nowrap">
                    {k.revoked ? (
                      <Badge tone="neutral">Revoked</Badge>
                    ) : confirmId === k.id ? (
                      <span className="inline-flex items-center gap-2">
                        <Button variant="danger" size="sm" onClick={() => onRevoke(k.id)}>
                          Confirm
                        </Button>
                        <Button variant="secondary" size="sm" onClick={() => setConfirmId(null)}>
                          Cancel
                        </Button>
                      </span>
                    ) : (
                      <button
                        type="button"
                        onClick={() => setConfirmId(k.id)}
                        className="inline-flex cursor-pointer items-center gap-1 rounded-md px-2 py-1 text-xs font-medium text-rose-600 hover:bg-rose-50"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                        Revoke
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <ApiDocs />
    </div>
  );
}
