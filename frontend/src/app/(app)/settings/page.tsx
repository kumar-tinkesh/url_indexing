"use client";

import { Bell, CheckCircle2, Lock, Mail, ShieldAlert, Trash2, User } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { toast } from "sonner";

import Badge from "@/components/ui/Badge";
import Button from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import ErrorText from "@/components/ui/ErrorText";
import Input from "@/components/ui/Input";
import PageHeader from "@/components/ui/PageHeader";
import { changePassword, deleteAccount, updateProfile } from "@/lib/api";
import { useAuth } from "@/lib/auth";

function useAction() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [ok, setOk] = useState<string | null>(null);
  async function run(fn: () => Promise<unknown>, success: string) {
    setBusy(true);
    setError(null);
    setOk(null);
    try {
      await fn();
      setOk(success);
      toast.success(success);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return { busy, error, ok, run };
}

export default function SettingsPage() {
  const { user, setUser } = useAuth();
  const router = useRouter();
  const [name, setName] = useState(user?.full_name ?? "");
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [deletePw, setDeletePw] = useState("");
  const [confirmDelete, setConfirmDelete] = useState(false);
  const profile = useAction();
  const notify = useAction();
  const pw = useAction();
  const del = useAction();
  if (!user) return null;

  return (
    <div className="max-w-2xl space-y-6">
      <PageHeader
        title="Settings"
        description="Manage your profile, notifications, password, and account."
      />

      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <User className="h-4 w-4 text-indigo-600" />
            <CardTitle>Profile</CardTitle>
          </div>
          <CardDescription>Update your display name and verify your email status.</CardDescription>
        </CardHeader>
        <CardContent>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              profile.run(async () => setUser(await updateProfile({ full_name: name })), "Profile saved");
            }}
            className="space-y-4"
          >
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 bg-slate-50/70 px-3.5 py-2.5 text-sm">
              <span className="flex items-center gap-2 text-slate-700">
                <Mail className="h-4 w-4 text-slate-400" />
                <strong className="font-medium text-slate-900">{user.email}</strong>
              </span>
              <Badge tone={user.email_verified ? "success" : "warning"} dot>
                {user.email_verified ? "Confirmed" : "Not confirmed"}
              </Badge>
            </div>
            <Input
              label="Full name"
              maxLength={255}
              placeholder="Your name"
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
            <div className="flex items-center gap-3">
              <Button type="submit" loading={profile.busy}>
                Save profile
              </Button>
              {profile.ok && (
                <span className="inline-flex items-center gap-1 text-xs font-medium text-emerald-700">
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  {profile.ok}
                </span>
              )}
            </div>
            <ErrorText message={profile.error} />
          </form>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Bell className="h-4 w-4 text-indigo-600" />
            <CardTitle>Email notifications</CardTitle>
          </div>
          <CardDescription>Choose when we send progress updates.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <label className="flex cursor-pointer items-center justify-between gap-4 rounded-xl border border-slate-200/80 px-4 py-3 text-sm transition-colors hover:bg-slate-50/60">
            <div>
              <div className="font-medium text-slate-900">Submission completion summary</div>
              <div className="text-xs text-slate-500">
                Email me when all index checks for a submission are complete.
              </div>
            </div>
            <input
              type="checkbox"
              checked={user.email_notifications}
              disabled={notify.busy}
              onChange={(e) =>
                notify.run(
                  async () => setUser(await updateProfile({ email_notifications: e.target.checked })),
                  "Notification preference saved",
                )
              }
              className="h-4 w-4 accent-indigo-600"
            />
          </label>
          <ErrorText message={notify.error} />
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Lock className="h-4 w-4 text-indigo-600" />
            <CardTitle>Change password</CardTitle>
          </div>
          <CardDescription>Updating your password logs out other active sessions.</CardDescription>
        </CardHeader>
        <CardContent>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              pw.run(async () => {
                setUser(await changePassword(current, next));
                setCurrent("");
                setNext("");
              }, "Password changed. Other devices were logged out.");
            }}
            className="space-y-4"
          >
            <Input
              label="Current password"
              type="password"
              required
              value={current}
              onChange={(e) => setCurrent(e.target.value)}
            />
            <Input
              label="New password"
              type="password"
              hint="Min 8 characters"
              required
              minLength={8}
              maxLength={72}
              value={next}
              onChange={(e) => setNext(e.target.value)}
            />
            <Button type="submit" loading={pw.busy}>
              {pw.busy ? "Saving…" : "Change password"}
            </Button>
            {pw.ok && <p className="text-xs font-medium text-emerald-700">{pw.ok}</p>}
            <ErrorText message={pw.error} />
          </form>
        </CardContent>
      </Card>

      <Card className="border-rose-200/80">
        <CardHeader>
          <div className="flex items-center gap-2">
            <ShieldAlert className="h-4 w-4 text-rose-600" />
            <CardTitle className="text-rose-950">Delete account</CardTitle>
          </div>
          <CardDescription>
            Permanently deletes your account, sites, submissions, API keys, and history. Unused credits are lost.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {confirmDelete ? (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                del.run(async () => {
                  await deleteAccount(deletePw);
                  setUser(null);
                  router.replace("/");
                }, "Account deleted");
              }}
              className="space-y-4 rounded-xl border border-rose-200 bg-rose-50/70 p-4"
            >
              <Input
                label="Confirm with your password"
                type="password"
                required
                value={deletePw}
                onChange={(e) => setDeletePw(e.target.value)}
              />
              <div className="flex flex-wrap gap-2">
                <Button type="submit" variant="danger" loading={del.busy}>
                  {del.busy ? "Deleting…" : "Delete my account"}
                </Button>
                <Button type="button" variant="secondary" onClick={() => setConfirmDelete(false)}>
                  Cancel
                </Button>
              </div>
              <ErrorText message={del.error} />
            </form>
          ) : (
            <Button variant="secondary" size="sm" onClick={() => setConfirmDelete(true)}>
              <Trash2 className="h-3.5 w-3.5 text-rose-600" />
              Delete account…
            </Button>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
