import { CheckCircle2, FileCheck2, MessageSquareText, ShieldCheck, Sparkles } from "lucide-react";

export function AuthVisual({
  eyebrow,
  title,
  points,
}: {
  eyebrow: string;
  title: string;
  points: string[];
}) {
  return (
    <div className="relative flex h-full w-full flex-col justify-between overflow-hidden rounded-[28px] bg-baize p-10 text-white shadow-[0_30px_80px_-40px_rgba(0,0,0,0.7)]">
      <div className="animate-drift pointer-events-none absolute -right-16 -top-16 h-64 w-64 rounded-full bg-teal" />
      <div className="animate-float-slow pointer-events-none absolute -bottom-20 -left-12 h-72 w-72 rounded-full bg-field-soft" />

      <div className="relative">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-teal px-3 py-1 text-[12px] font-medium text-white">
          <Sparkles size={13} />
          {eyebrow}
        </span>
        <h2 className="mt-6 max-w-[18ch] font-display text-[34px] leading-[1.15] text-white">
          {title}
        </h2>
      </div>

      <div className="relative my-8">
        <div className="animate-float mx-auto w-[82%] rotate-[-2deg] rounded-2xl border border-rule bg-sheet p-5 text-graphite shadow-[0_24px_50px_-24px_rgba(0,0,0,0.55)]">
          <div className="flex items-center justify-between border-b border-rule pb-2">
            <span className="text-[11px] font-medium uppercase tracking-[0.12em] text-slate">
              Share purchase agreement
            </span>
            <span className="rounded-full bg-baize-wash px-2 py-0.5 text-[10px] font-medium text-baize">
              Saved
            </span>
          </div>
          <p className="mt-3 font-display text-[17px] leading-snug text-graphite">
            2. Liability cap
          </p>
          <p className="mt-1.5 font-serif text-[14px] leading-relaxed text-slate">
            The Seller&apos;s aggregate liability shall not exceed{" "}
            <span className="rounded bg-rose-wash px-1 font-medium text-rose line-through">
              INR 3,000,000
            </span>{" "}
            <span className="rounded bg-teal-wash px-1 font-medium text-teal">
              INR 4,000,000
            </span>
          </p>
          <div className="mt-3 flex items-center gap-2 text-[11px] text-slate">
            <MessageSquareText size={13} className="text-plum" />
            Maya approved for these versions
          </div>
        </div>

        <div className="animate-float-slow absolute -bottom-6 right-0 flex items-center gap-2 rounded-2xl border border-rule bg-sheet px-3.5 py-2.5 text-[12px] font-medium text-graphite shadow-[0_18px_40px_-20px_rgba(0,0,0,0.55)]">
          <span className="flex h-6 w-6 items-center justify-center rounded-full bg-baize text-white">
            <FileCheck2 size={13} />
          </span>
          Approval bound to two versions
        </div>
        <div className="animate-float absolute -left-2 top-10 flex items-center gap-1.5 rounded-full border border-rule bg-sheet px-3 py-1.5 text-[11px] font-medium text-graphite shadow-lg [animation-delay:1.2s]">
          <ShieldCheck size={13} className="text-teal" />
          Case private
        </div>
      </div>

      <ul className="relative space-y-2.5">
        {points.map((point) => (
          <li key={point} className="flex items-start gap-2 text-[14px] text-white">
            <CheckCircle2 size={16} className="mt-0.5 shrink-0 text-gold" />
            {point}
          </li>
        ))}
      </ul>
    </div>
  );
}
