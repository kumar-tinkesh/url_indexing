"use client";

import { CheckCircle2, SlidersHorizontal } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { toast } from "sonner";

import Button from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import ErrorText from "@/components/ui/ErrorText";
import Input from "@/components/ui/Input";
import { adminPermissions, adminUpdateUser } from "@/lib/api";
import type { AdminUserUpdate, PermissionInfo, User } from "@/lib/types";

const MAX_BATCH = 10_000;

export default function PermissionsCard({ user, onSaved }: { user: User; onSaved: (u: User) => void }) {
  const [info, setInfo] = useState<PermissionInfo[]>([]);
  const [perms, setPerms] = useState<Record<string, boolean>>(user.permissions);
  const [batch, setBatch] = useState(String(user.max_batch_size));
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    adminPermissions().then(setInfo).catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    setPerms(user.permissions);
    setBatch(String(user.max_batch_size));
  }, [user]);

  const batchNum = Number(batch);
  const batchValid = Number.isInteger(batchNum) && batchNum >= 1 && batchNum <= MAX_BATCH;

  const changes = useMemo<AdminUserUpdate>(() => {
    const c: AdminUserUpdate = {};
    const changedPerms = Object.fromEntries(
      info
        .filter((p) => !!perms[p.key] !== !!user.permissions[p.key])
        .map((p) => [p.key, !!perms[p.key]]),
    );
    if (Object.keys(changedPerms).length) c.permissions = changedPerms;
    if (batchValid && batchNum !== user.max_batch_size) c.max_batch_size = batchNum;
    return c;
  }, [info, perms, user, batchNum, batchValid]);
  const dirty = Object.keys(changes).length > 0;

  async function save() {
    setBusy(true);
    setError(null);
    setSaved(false);
    try {
      onSaved(await adminUpdateUser(user.id, changes));
      setSaved(true);
      toast.success("Permissions updated");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2">
          <SlidersHorizontal className="h-4 w-4 text-indigo-600" />
          <CardTitle>Permissions &amp; Limits</CardTitle>
        </div>
        {user.role === "admin" && (
          <CardDescription>Admins have all permissions enabled regardless of these toggles.</CardDescription>
        )}
      </CardHeader>

      <CardContent className="space-y-5">
        <ul className="divide-y divide-slate-100">
          {info.map((p) => (
            <li key={p.key} className="flex items-start justify-between gap-4 py-3 first:pt-0 last:pb-0">
              <div>
                <div className="text-sm font-medium text-slate-900">{p.label}</div>
                <div className="text-xs text-slate-500">{p.description}</div>
              </div>
              <Toggle
                checked={!!perms[p.key]}
                onChange={(v) => {
                  setSaved(false);
                  setPerms((cur) => ({ ...cur, [p.key]: v }));
                }}
                label={p.label}
              />
            </li>
          ))}
        </ul>

        <div className="max-w-52 border-t border-slate-100 pt-4">
          <Input
            label="Max URLs per batch"
            type="number"
            min={1}
            max={MAX_BATCH}
            value={batch}
            error={!batchValid ? `Enter 1 – ${MAX_BATCH}` : null}
            onChange={(e) => {
              setSaved(false);
              setBatch(e.target.value);
            }}
          />
        </div>

        <div className="flex items-center gap-3">
          <Button onClick={save} loading={busy} disabled={!dirty || busy || !batchValid}>
            {busy ? "Saving…" : "Save changes"}
          </Button>
          {saved && !dirty && (
            <span className="inline-flex items-center gap-1 text-xs font-medium text-emerald-700">
              <CheckCircle2 className="h-3.5 w-3.5" />
              Saved
            </span>
          )}
        </div>
        <ErrorText message={error} />
      </CardContent>
    </Card>
  );
}

function Toggle({ checked, onChange, label }: { checked: boolean; onChange: (v: boolean) => void; label: string }) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-label={label}
      onClick={() => onChange(!checked)}
      className={`relative h-6 w-11 shrink-0 cursor-pointer rounded-full transition-colors ${
        checked ? "bg-indigo-600" : "bg-slate-200"
      }`}
    >
      <span
        className={`absolute top-0.5 h-5 w-5 rounded-full bg-white shadow-2xs transition-all ${
          checked ? "left-5.5" : "left-0.5"
        }`}
      />
    </button>
  );
}
