import Link from "next/link";

export function Logo({ href = "/", light = false }: { href?: string; light?: boolean }) {
  return (
    <Link href={href} className="group inline-flex items-center gap-2.5">
      <span className="flex h-8 w-8 items-center justify-center rounded-[10px] bg-teal shadow-[0_6px_16px_-6px_rgba(155,57,34,0.7)] transition-transform duration-300 group-hover:-rotate-6 group-hover:scale-110">
        <svg width="18" height="18" viewBox="0 0 32 32" aria-hidden>
          <rect x="6" y="4" width="20" height="24" rx="3" fill="none" stroke="#ffffff" strokeWidth="1.8" />
          <line x1="11" y1="4" x2="11" y2="28" stroke="#ffffff" strokeWidth="1.8" />
          <line x1="15" y1="11" x2="22" y2="11" stroke="#ffffff" strokeWidth="1.4" strokeLinecap="round" />
          <line x1="15" y1="16" x2="22" y2="16" stroke="#ffffff" strokeWidth="1.4" strokeLinecap="round" />
          <line x1="15" y1="21" x2="19" y2="21" stroke="#ffffff" strokeWidth="1.4" strokeLinecap="round" />
        </svg>
      </span>
      <span
        className={`font-display text-[21px] leading-none transition-colors duration-300 ${
          light ? "text-white group-hover:text-gold" : "text-graphite group-hover:text-baize"
        }`}
      >
        Clause<span className={light ? "text-gold" : "text-baize"}>board</span>
      </span>
    </Link>
  );
}
