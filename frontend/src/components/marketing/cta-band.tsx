import { ArrowRight, Sparkles } from "lucide-react";
import Link from "next/link";

export function CtaBand() {
  return (
    <section className="relative overflow-hidden rounded-[30px] border border-field-line bg-teal p-8 text-white shadow-[0_30px_80px_-40px_rgba(0,0,0,0.7)] sm:p-12">
      <div className="animate-drift pointer-events-none absolute -right-16 -top-20 h-56 w-56 rounded-full bg-baize" />
      <div className="animate-float-slow pointer-events-none absolute -bottom-24 left-10 h-56 w-56 rounded-full bg-field-soft" />
      <div className="relative flex flex-wrap items-center justify-between gap-8">
        <div className="max-w-[46ch]">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-baize px-3 py-1 text-[12px] font-medium text-white">
            <Sparkles size={13} className="text-gold" />
            Ready to look inside?
          </span>
          <h2 className="mt-4 text-[32px] leading-[1.12] text-white sm:text-[40px]">
            Open a case and see every version, note and approval.
          </h2>
          <p className="mt-3 text-[15px] leading-relaxed text-white">
            The demo runs locally with sample firms and cases. No signup is needed to look
            around.
          </p>
        </div>
        <div className="flex flex-wrap gap-3">
          <Link
            href="/login"
            className="group inline-flex h-11 items-center gap-2 rounded-full bg-white px-6 text-[15px] font-medium text-baize shadow-[0_16px_36px_-18px_rgba(0,0,0,0.5)] transition-all duration-200 hover:-translate-y-0.5 hover:bg-gold-wash"
          >
            Open the demo
            <ArrowRight size={16} className="transition-transform duration-200 group-hover:translate-x-1" />
          </Link>
          <Link
            href="/register"
            className="inline-flex h-11 items-center rounded-full border border-white bg-baize px-6 text-[15px] font-medium text-white transition-all duration-200 hover:-translate-y-0.5 hover:bg-field"
          >
            Register a firm
          </Link>
        </div>
      </div>
    </section>
  );
}
