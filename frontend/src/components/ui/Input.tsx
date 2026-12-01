"use client";

import { Eye, EyeOff } from "lucide-react";
import { useState } from "react";

import { cn } from "@/lib/cn";

type Props = React.InputHTMLAttributes<HTMLInputElement> & {
  label?: string;
  hint?: string;
  error?: string | null;
  icon?: React.ReactNode;
};

export default function Input({
  label,
  hint,
  error,
  icon,
  type,
  className,
  ...props
}: Props) {
  const [showPassword, setShowPassword] = useState(false);
  const isPassword = type === "password";
  const resolvedType = isPassword ? (showPassword ? "text" : "password") : type;

  const field = (
    <div className="relative flex items-center">
      {icon && (
        <span className="pointer-events-none absolute left-3 text-slate-400">
          {icon}
        </span>
      )}
      <input
        {...props}
        type={resolvedType}
        className={cn(
          "h-10 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-900 shadow-2xs transition-colors",
          "placeholder:text-slate-400",
          "focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/15",
          "disabled:cursor-not-allowed disabled:bg-slate-50 disabled:text-slate-500",
          icon && "pl-9",
          isPassword && "pr-10",
          error && "border-rose-300 focus:border-rose-500 focus:ring-rose-500/15",
          className,
        )}
      />
      {isPassword && (
        <button
          type="button"
          tabIndex={-1}
          onClick={() => setShowPassword((v) => !v)}
          aria-label={showPassword ? "Hide password" : "Show password"}
          className="absolute right-2.5 rounded p-1 text-slate-400 transition-colors hover:text-slate-600"
        >
          {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
        </button>
      )}
    </div>
  );

  if (!label && !hint && !error) return field;

  return (
    <label className="block space-y-1.5">
      {label && <span className="block text-sm font-medium text-slate-700">{label}</span>}
      {field}
      {hint && !error && <span className="block text-xs text-slate-500">{hint}</span>}
      {error && <span className="block text-xs text-rose-600">{error}</span>}
    </label>
  );
}
