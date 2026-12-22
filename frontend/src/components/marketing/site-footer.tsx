import Link from "next/link";

import { Logo } from "@/components/brand/logo";

export function SiteFooter() {
  return (
    <footer className="mt-10 border-t border-field-line bg-field-soft">
      <div className="mx-auto flex max-w-[1280px] flex-col gap-6 px-6 py-10 text-[13px] text-field-muted md:flex-row md:items-center md:justify-between">
        <div className="flex flex-col gap-3">
          <Logo light />
          <p className="max-w-[42ch] text-[13px] leading-relaxed">
            A local prototype for legal drafting, review and merge. Sample cases are
            fictional.
          </p>
        </div>
        <nav aria-label="Footer" className="flex flex-wrap gap-2">
          {[
            { href: "/login", label: "Sign in" },
            { href: "/register", label: "Register a firm" },
            { href: "#access", label: "Access" },
            { href: "#faq", label: "FAQ" },
          ].map((item) => (
            <Link
              key={item.label}
              href={item.href}
              className="rounded-full border border-transparent px-3 py-1.5 transition-all duration-200 hover:border-field-line hover:bg-field hover:text-field-ink"
            >
              {item.label}
            </Link>
          ))}
        </nav>
        <p className="max-w-[34ch] text-[12px] leading-relaxed">
          Sample agreements are examples, not legal templates.
        </p>
      </div>
    </footer>
  );
}
