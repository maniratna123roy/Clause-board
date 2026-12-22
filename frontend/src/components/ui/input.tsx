"use client";

import type { InputHTMLAttributes, TextareaHTMLAttributes } from "react";

import { cn } from "@/lib/utils/cn";

const base =
  "h-10 w-full rounded-full border border-rule bg-sheet px-4 text-[15px] text-graphite " +
  "transition-all duration-200 placeholder:text-slate/70 hover:border-rule-strong " +
  "focus:border-baize focus:outline-none focus:ring-4 focus:ring-baize/10";

export function Input({ className, ...rest }: InputHTMLAttributes<HTMLInputElement>) {
  return <input {...rest} className={cn(base, className)} />;
}

export function Textarea({
  className,
  ...rest
}: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <textarea {...rest} className={cn(base, "h-auto rounded-xl py-2", className)} />;
}
