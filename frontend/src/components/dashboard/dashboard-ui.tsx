import Link from "next/link";
import type { LucideIcon } from "lucide-react";
import { ArrowRight, FolderOpen } from "lucide-react";
import type { ReactNode } from "react";

import { tones, type Tone } from "@/components/dashboard/dashboard-hero";

export function CaseCard({
  id,
  code,
  name,
  tone = "teal",
  index = 0,
}: {
  id: string;
  code: string;
  name: string;
  tone?: Tone;
  index?: number;
}) {
  const color = tones[tone];
  return (
    <Link
      href={`/cases/${id}`}
      style={{ animationDelay: `${index * 70}ms` }}
      className={`hover-lift animate-fade-up group relative overflow-hidden rounded-2xl border border-rule bg-sheet p-5 ${color.border}`}
    >
      <span className={`absolute inset-x-0 top-0 h-1 ${color.tile}`} />
      <div className="flex items-start gap-3">
        <span
          className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${color.tile} text-white transition-transform duration-300 group-hover:-rotate-6`}
        >
          <FolderOpen size={18} strokeWidth={1.75} />
        </span>
        <div className="min-w-0">
          <span className="font-mono text-[11px] font-medium uppercase tracking-[0.1em] text-slate">
            {code}
          </span>
          <p className="mt-0.5 font-display text-[21px] leading-snug text-graphite">{name}</p>
        </div>
      </div>
      <span className="mt-4 inline-flex items-center gap-1 text-[13px] font-medium text-baize">
        Open case
        <ArrowRight size={14} className="transition-transform duration-200 group-hover:translate-x-1" />
      </span>
    </Link>
  );
}

export function QuickLink({
  href,
  label,
  description,
  icon: Icon,
  tone = "teal",
}: {
  href: string;
  label: string;
  description: string;
  icon: LucideIcon;
  tone?: Tone;
}) {
  const color = tones[tone];
  return (
    <Link
      href={href}
      className={`hover-lift group flex items-center gap-3 rounded-2xl border border-rule bg-sheet p-4 ${color.border}`}
    >
      <span className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${color.tile} text-white`}>
        <Icon size={18} strokeWidth={1.75} />
      </span>
      <span className="min-w-0">
        <span className="block text-[14px] font-medium text-graphite">{label}</span>
        <span className="block text-[12px] leading-snug text-slate">{description}</span>
      </span>
      <ArrowRight size={15} className="ml-auto shrink-0 text-slate transition-transform duration-200 group-hover:translate-x-1 group-hover:text-baize" />
    </Link>
  );
}

export function InfoCard({
  title,
  icon: Icon,
  tone = "teal",
  children,
}: {
  title: string;
  icon: LucideIcon;
  tone?: Tone;
  children: ReactNode;
}) {
  const color = tones[tone];
  return (
    <section className="rounded-2xl border border-rule bg-sheet p-5 shadow-[0_16px_40px_-34px_rgba(12,12,12,0.6)]">
      <div className="flex items-center gap-2.5">
        <span className={`flex h-8 w-8 items-center justify-center rounded-xl ${color.tile} text-white`}>
          <Icon size={15} strokeWidth={1.75} />
        </span>
        <h2 className="text-[17px] text-graphite">{title}</h2>
      </div>
      <div className="mt-3 text-[13px] leading-relaxed text-slate">{children}</div>
    </section>
  );
}
