"use client";

import { useState } from "react";
import { toast } from "sonner";

import Button from "@/components/ui/Button";
import ErrorText from "@/components/ui/ErrorText";
import Input from "@/components/ui/Input";
import { adminAdjustCredits } from "@/lib/api";
import type { CreditAction, User } from "@/lib/types";

const ACTIONS: { value: CreditAction; label: string }[] = [
  { value: "add", label: "Add" },
  { value: "remove", label: "Remove" },
  { value: "set", label: "Set to" },
];

export default function CreditAdjustForm({
  user,
  onDone,
}: {
  user: User;
  onDone: (updated: User) => void;
}) {
  const [action, setAction] = useState<CreditAction>("add");
  const [amount, setAmount] = useState("");
  const [note, setNote] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const n = Number(amount);
  const valid = amount !== "" && Number.isInteger(n) && n >= 0;
  const preview = !valid
    ? null
    : action === "add"
      ? user.credits + n
      : action === "remove"
        ? user.credits - n
        : n;

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!valid) return;
    setError(null);
    setBusy(true);
    try {
      const updated = await adminAdjustCredits(user.id, action, n, note);
      setAmount("");
      setNote("");
      onDone(updated);
      toast.success(`Credits updated (balance: ${updated.credits})`);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={onSubmit} className="space-y-4">
      <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-1">
        {ACTIONS.map((a) => (
          <button
            key={a.value}
            type="button"
            onClick={() => setAction(a.value)}
            className={`cursor-pointer rounded-md px-3 py-1.5 text-xs font-semibold transition-all ${
              action === a.value
                ? "bg-white text-indigo-700 shadow-2xs"
                : "text-slate-600 hover:text-slate-900"
            }`}
          >
            {a.label}
          </button>
        ))}
      </div>

      <Input
        label="Amount"
        type="number"
        min={0}
        step={1}
        placeholder="100"
        required
        value={amount}
        onChange={(e) => setAmount(e.target.value)}
      />
      <Input
        label="Note (optional)"
        placeholder="e.g. Monthly top-up"
        maxLength={500}
        value={note}
        onChange={(e) => setNote(e.target.value)}
      />

      {preview !== null && (
        <div
          className={`rounded-lg border px-3 py-2 text-xs font-medium ${
            preview < 0
              ? "border-rose-200 bg-rose-50 text-rose-700"
              : "border-slate-200 bg-slate-50 text-slate-700"
          }`}
        >
          New balance: {user.credits} → <strong className="font-bold">{preview}</strong>
          {preview < 0 && " (insufficient credits)"}
        </div>
      )}

      <ErrorText message={error} />

      <Button type="submit" loading={busy} disabled={busy || !valid || (preview ?? 0) < 0}>
        {busy ? "Saving…" : "Apply adjustment"}
      </Button>
    </form>
  );
}
