import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";

export type Tone = "teal" | "plum" | "rose" | "sky" | "ochre" | "baize";

export const tones: Record<
  Tone,
  { wash: string; tile: string; border: string; chip: string; bar: string }
> = {
  teal: {
    wash: "bg-teal-wash",
    tile: "bg-teal",
    border: "hover:border-teal",
    chip: "bg-sheet text-teal",
    bar: "bg-teal",
  },
  plum: {
    wash: "bg-plum-wash",
    tile: "bg-plum",
    border: "hover:border-plum",
    chip: "bg-sheet text-plum",
    bar: "bg-plum",
  },
  rose: {
    wash: "bg-rose-wash",
    tile: "bg-rose",
    border: "hover:border-rose",
    chip: "bg-sheet text-rose",
    bar: "bg-rose",
  },
  sky: {
    wash: "bg-sky-wash",
    tile: "bg-sky",
    border: "hover:border-sky",
    chip: "bg-sheet text-sky",
    bar: "bg-sky",
  },
  ochre: {
    wash: "bg-ochre-wash",
    tile: "bg-ochre",
    border: "hover:border-ochre",
    chip: "bg-sheet text-ochre",
    bar: "bg-ochre",
  },
  baize: {
    wash: "bg-baize-wash",
    tile: "bg-baize",
    border: "hover:border-baize",
    chip: "bg-sheet text-baize",
    bar: "bg-baize",
  },
};

export function DashboardHero({
  eyebrow,
  title,
  description,
  tone = "teal",
  icon: Icon,
  children,
}: {
  eyebrow: string;
  title: string;
  description?: string;
  tone?: Tone;
  icon: LucideIcon;
  children?: ReactNode;
}) {
  const color = tones[tone];
  return (
    <section
      className={`animate-fade-up relative overflow-hidden rounded-[26px] border border-rule ${color.wash} p-6 shadow-[0_24px_60px_-40px_rgba(12,12,12,0.6)] sm:p-8`}
    >
      <div className="relative flex flex-wrap items-start justify-between gap-6">
        <div className="min-w-0 max-w-[56ch]">
          <span className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-[12px] font-medium ${color.chip}`}>
            <Icon size={14} strokeWidth={1.75} />
            {eyebrow}
          </span>
          <h1 className="mt-3 text-[30px] leading-tight text-graphite sm:text-[36px]">{title}</h1>
          {description ? (
            <p className="mt-2 text-[14px] leading-relaxed text-slate">{description}</p>
          ) : null}
        </div>
        <div className="flex flex-wrap items-center gap-2">{children}</div>
      </div>
    </section>
  );
}

export function StatCard({
  label,
  value,
  icon: Icon,
  tone = "teal",
  index = 0,
}: {
  label: string;
  value: number | string | undefined;
  icon: LucideIcon;
  tone?: Tone;
  index?: number;
}) {
  const color = tones[tone];
  return (
    <div
      style={{ animationDelay: `${index * 70}ms` }}
      className={`hover-lift animate-fade-up rounded-2xl border border-rule ${color.wash} p-5 ${color.border}`}
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-[12px] font-medium uppercase tracking-[0.08em] text-slate">{label}</p>
          <p className="mt-2 text-[34px] font-semibold leading-none tabular-nums text-graphite">
            {value ?? 0}
          </p>
        </div>
        <span
          className={`flex h-10 w-10 items-center justify-center rounded-xl ${color.tile} text-white shadow-[0_10px_22px_-12px_rgba(12,12,12,0.7)]`}
        >
          <Icon size={18} strokeWidth={1.75} />
        </span>
      </div>
      <div className="mt-4 flex items-end gap-1.5" aria-hidden>
        {[9, 15, 11, 20, 16, 24].map((height, step) => (
          <span
            key={step}
            style={{ height }}
            className={`w-1.5 rounded-full ${color.bar} ${step < 4 ? "opacity-70" : "opacity-30"}`}
          />
        ))}
      </div>
    </div>
  );
}
