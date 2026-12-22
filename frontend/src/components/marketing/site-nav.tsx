"use client";

import { ArrowRight } from "lucide-react";
import Link from "next/link";

import { Logo } from "@/components/brand/logo";
import { useSession } from "@/lib/auth/session-provider";

export function SiteNav() {
  const { me } = useSession();

  const links = [
    { href: "#access", label: "Access" },
    { href: "#evidence", label: "Evidence" },
    { href: "#merging", label: "Merging" },
    { href: "#approval", label: "Approval" },
    { href: "#faq", label: "FAQ" },
  ];

  return (
    <header className="sticky top-0 z-40 border-b border-field-line bg-field">
      <div className="mx-auto flex max-w-[1280px] items-center justify-between gap-4 px-6 py-3.5">
        <Logo light />
        <nav aria-label="Landing sections" className="hidden items-center gap-1 text-[14px] md:flex">
          {links.map((link) => (
            <a
              key={link.href}
              href={link.href}
              className="rounded-full px-3.5 py-1.5 text-field-muted transition-all duration-200 hover:-translate-y-0.5 hover:bg-field-soft hover:text-field-ink"
            >
              {link.label}
            </a>
          ))}
        </nav>
        <div className="flex items-center gap-3 text-[14px]">
          {me ? (
            <Link
              href="/dashboard"
              className="group inline-flex h-9 items-center gap-1.5 rounded-full bg-gold px-5 text-[13px] font-semibold text-field transition-all duration-200 hover:-translate-y-0.5 hover:bg-white"
            >
              Go to my dashboard
              <ArrowRight size={14} className="transition-transform duration-200 group-hover:translate-x-1" />
            </Link>
          ) : (
            <>
              <Link href="/login" className="hidden font-medium text-field-ink transition-colors hover:text-gold sm:inline">
                Sign in
              </Link>
              <Link
                href="/login"
                className="group inline-flex h-9 items-center gap-1.5 rounded-full bg-gold px-5 text-[13px] font-semibold text-field transition-all duration-200 hover:-translate-y-0.5 hover:bg-white"
              >
                Open the demo
                <ArrowRight size={14} className="transition-transform duration-200 group-hover:translate-x-1" />
              </Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
