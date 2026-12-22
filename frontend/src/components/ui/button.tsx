"use client";

import type { ButtonHTMLAttributes, ReactNode } from "react";

import { cn } from "@/lib/utils/cn";

type Variant = "primary" | "secondary" | "ghost" | "danger";

const styles: Record<Variant, string> = {
  primary:
    "bg-teal text-white shadow-[0_8px_20px_-10px_rgba(155,57,34,0.8)] hover:bg-baize hover:shadow-[0_12px_26px_-10px_rgba(155,57,34,0.75)] active:scale-[0.97]",
  secondary:
    "border border-rule-strong bg-sheet text-graphite hover:border-baize hover:bg-baize-wash hover:text-baize active:scale-[0.97]",
  ghost: "text-baize underline-offset-4 hover:bg-baize-wash hover:no-underline active:scale-[0.97]",
  danger: "border border-oxblood text-oxblood hover:bg-oxblood-wash active:scale-[0.97]",
};

export function Button({
  variant = "primary",
  loading = false,
  className,
  children,
  ...rest
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: Variant;
  loading?: boolean;
  children: ReactNode;
}) {
  return (
    <button
      {...rest}
      disabled={rest.disabled || loading}
      className={cn(
        "inline-flex h-9 items-center justify-center rounded-full px-5 text-[15px] font-medium",
        "transition-all duration-200 disabled:pointer-events-none disabled:opacity-50",
        styles[variant],
        className,
      )}
    >
      {loading ? "Saving…" : children}
    </button>
  );
}
