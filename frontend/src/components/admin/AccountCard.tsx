"use client";

import { CheckCircle2, Mail, ShieldCheck } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import Badge from "@/components/ui/Badge";
import Button from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import ErrorText from "@/components/ui/ErrorText";
import { adminSendPasswordReset, adminUpdateUser } from "@/lib/api";
import type { AdminUserUpdate, User } from "@/lib/types";

type Action = { label: string; confirm: string; changes: AdminUserUpdate; danger?: boolean };

export default function AccountCard({
  user,
  isSelf,
  onSaved,
}: {
  user: User;
  isSelf: boolean;
  onSaved: (u: User) => void;
}) {
  const [pending, setPending] = useState<Action | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [info, setInfo] = useState<string | null>(null);

  async function sendReset() {
    setError(null);
    setInfo(null);
    try {
      const res = await adminSendPasswordReset(user.id);
      setInfo(res.message);
      toast.success("Password reset email sent");
    } catch (err) {
      setError((err as Error).message);
    }
  }

  const actions: Action[] = [
    user.is_active
      ? {
          label: "Block user",
          confirm: `Block ${user.email}? They will be logged out and blocked from the app and API.`,
          changes: { is_active: false },
          danger: true,
        }
      : { label: "Unblock user", confirm: `Unblock ${user.email}?`, changes: { is_active: true } },
    ...(user.email_verified
      ? []
      : [
          {
            label: "Mark email confirmed",
            confirm: `Mark ${user.email} as confirmed? They receive the signup bonus if not awarded yet.`,
            changes: { email_verified: true } as AdminUserUpdate,
          },
        ]),
    user.role === "admin"
      ? {
          label: "Remove admin",
          confirm: `Demote ${user.email} to a standard user?`,
          changes: { role: "user" },
          danger: true,
        }
      : {
          label: "Make admin",
          confirm: `Grant ${user.email} full admin access?`,
          changes: { role: "admin" },
        },
  ];

  async function apply(a: Action) {
    setBusy(true);
    setError(null);
    try {
      onSaved(await adminUpdateUser(user.id, a.changes));
      setPending(null);
      toast.success("Account updated");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card>
      <CardHeader className="flex items-center gap-2">
        <ShieldCheck className="h-4 w-4 text-indigo-600" />
        <CardTitle>Account</CardTitle>
      </CardHeader>

      <CardContent className="space-y-4">
        <dl className="grid grid-cols-2 gap-y-2.5 text-sm">
          <dt className="text-slate-500">Status</dt>
          <dd>
            <Badge tone={user.is_active ? "success" : "danger"} dot>
              {user.is_active ? "Active" : "Blocked"}
            </Badge>
          </dd>
          <dt className="text-slate-500">Role</dt>
          <dd>
            <Badge tone={user.role === "admin" ? "indigo" : "neutral"}>{user.role}</Badge>
          </dd>
          <dt className="text-slate-500">Email</dt>
          <dd>
            <Badge tone={user.email_verified ? "success" : "warning"}>
              {user.email_verified ? "Confirmed" : "Not confirmed"}
            </Badge>
          </dd>
        </dl>

        {isSelf ? (
          <p className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-500">
            This is your own account. Ask another admin to modify your status or role.
          </p>
        ) : pending ? (
          <div className="space-y-3 rounded-xl border border-slate-200 bg-slate-50/90 p-3.5 text-sm">
            <p className="text-slate-700">{pending.confirm}</p>
            <div className="flex flex-wrap gap-2">
              <Button
                variant={pending.danger ? "danger" : "primary"}
                size="sm"
                onClick={() => apply(pending)}
                loading={busy}
              >
                {busy ? "Saving…" : "Confirm"}
              </Button>
              <Button variant="secondary" size="sm" onClick={() => setPending(null)} disabled={busy}>
                Cancel
              </Button>
            </div>
          </div>
        ) : (
          <div className="flex flex-wrap gap-2 border-t border-slate-100 pt-4">
            {actions.map((a) => (
              <Button key={a.label} variant="secondary" size="sm" onClick={() => setPending(a)}>
                {a.label}
              </Button>
            ))}
            {user.is_active && (
              <Button variant="secondary" size="sm" onClick={sendReset}>
                <Mail className="h-3.5 w-3.5" />
                Send password reset
              </Button>
            )}
          </div>
        )}

        {info && (
          <div className="flex items-center gap-1.5 text-xs font-medium text-emerald-700">
            <CheckCircle2 className="h-3.5 w-3.5" />
            <span>{info}</span>
          </div>
        )}
        <ErrorText message={error} />
      </CardContent>
    </Card>
  );
}
