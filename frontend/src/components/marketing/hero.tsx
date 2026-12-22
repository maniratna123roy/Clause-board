import { ArrowRight, CheckCircle2, ShieldCheck, Sparkles, UsersRound } from "lucide-react";
import Link from "next/link";

import { HeroRedline } from "@/components/marketing/hero-redline";

const stats = [
  { icon: UsersRound, label: "3 roles", note: "Partner, editor, reviewer", tone: "text-gold" },
  { icon: ShieldCheck, label: "Case private", note: "Server-side checks on every read", tone: "text-teal" },
  { icon: CheckCircle2, label: "8 AI scenarios", note: "A person decides every change", tone: "text-sky" },
];

export function Hero() {
  return (
    <section className="relative overflow-hidden bg-field">
      <div className="pointer-events-none absolute inset-0">
        <div className="animate-drift absolute -left-24 top-10 h-72 w-72 rounded-full bg-field-soft" />
        <div className="animate-float-slow absolute right-0 top-24 h-80 w-80 rounded-full bg-field-soft" />
      </div>
      <div className="relative mx-auto grid max-w-[1280px] items-center gap-12 px-6 py-16 lg:grid-cols-12 lg:py-24">
        <div className="animate-fade-up lg:col-span-5">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-field-line bg-field-soft px-3.5 py-1.5 text-[12px] font-medium text-gold">
            <Sparkles size={13} />
            A private workspace for law firms
          </span>
          <h1 className="mt-5 text-[44px] leading-[1.06] text-field-ink sm:text-[56px] lg:text-[62px]">
            See what changed, who changed it, and what&apos;s{" "}
            <span className="text-gold">approved</span>.
          </h1>
          <p className="mt-6 max-w-[56ch] text-[17px] leading-[1.65] text-field-muted">
            Clauseboard is where law firms draft, review and merge agreements. Every comment
            points to its source, and nothing is merged until a partner approves the exact
            versions.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link
              href="/login"
              className="group inline-flex h-11 items-center gap-2 rounded-full bg-gold px-6 text-[15px] font-semibold text-field shadow-[0_16px_36px_-18px_rgba(0,0,0,0.7)] transition-all duration-300 hover:-translate-y-0.5 hover:bg-white"
            >
              Open the demo
              <ArrowRight size={16} className="transition-transform duration-200 group-hover:translate-x-1" />
            </Link>
            <a
              href="#approval"
              className="inline-flex h-11 items-center rounded-full border border-field-line bg-field-soft px-6 text-[15px] font-medium text-field-ink transition-all duration-200 hover:-translate-y-0.5 hover:border-gold hover:text-gold"
            >
              How approval works
            </a>
          </div>
          <dl className="mt-9 grid gap-3 sm:grid-cols-3">
            {stats.map((stat) => {
              const Icon = stat.icon;
              return (
                <div
                  key={stat.label}
                  className="rounded-2xl border border-field-line bg-field-soft p-3 transition-all duration-200 hover:-translate-y-0.5 hover:border-gold"
                >
                  <dt className="flex items-center gap-1.5 text-[13px] font-medium text-field-ink">
                    <Icon size={14} className={stat.tone} />
                    {stat.label}
                  </dt>
                  <dd className="mt-0.5 text-[12px] leading-snug text-field-muted">{stat.note}</dd>
                </div>
              );
            })}
          </dl>
        </div>

        <div className="animate-fade-up relative lg:col-span-7 [animation-delay:120ms]">
          <div className="absolute -left-4 top-10 z-10 hidden animate-float rounded-2xl border border-rule bg-sheet px-3.5 py-2.5 text-[12px] font-medium text-graphite shadow-[0_16px_36px_-20px_rgba(0,0,0,0.6)] sm:flex sm:items-center sm:gap-2">
            <span className="flex h-6 w-6 items-center justify-center rounded-full bg-plum text-white">
              <ShieldCheck size={13} />
            </span>
            Bound to exact versions
          </div>
          <div className="absolute -bottom-5 right-2 z-10 hidden animate-float-slow rounded-2xl border border-rule bg-sheet px-3.5 py-2.5 text-[12px] font-medium text-graphite shadow-[0_16px_36px_-20px_rgba(0,0,0,0.6)] sm:flex sm:items-center sm:gap-2 [animation-delay:1.4s]">
            <span className="flex h-6 w-6 items-center justify-center rounded-full bg-teal text-[10px] font-semibold text-white">
              MS
            </span>
            Live edits and presence
          </div>
          <div className="rounded-[28px] border border-field-line bg-field-soft p-3 transition-transform duration-300 hover:-translate-y-1">
            <HeroRedline />
          </div>
        </div>
      </div>
    </section>
  );
}
