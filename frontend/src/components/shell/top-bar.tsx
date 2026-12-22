"use client";

import { usePathname } from "next/navigation";

import { Logo } from "@/components/brand/logo";
import { UserMenu } from "@/components/shell/user-menu";
import { useCase } from "@/lib/api/hooks/use-cases";

export function TopBar({ area }: { area: string }) {
  const pathname = usePathname();
  const match = pathname.match(/^\/cases\/([^/]+)/);
  const caseId = match ? decodeURIComponent(match[1]) : "";
  const { data: caseData } = useCase(caseId);
  const label = caseId ? (caseData ? `${caseData.code} · ${caseData.name}` : "Case") : area;

  return (
    <header className="sticky top-0 z-30 border-b border-field-line bg-field">
      <div className="mx-auto flex h-14 max-w-[1680px] items-center justify-between gap-4 px-4 sm:px-6">
        <div className="flex min-w-0 items-center gap-3">
          <Logo href="/dashboard" light />
          <span aria-hidden className="hidden h-4 w-px bg-field-line sm:block" />
          <span className="truncate rounded-full border border-field-line bg-field-soft px-3 py-1 text-[12px] font-medium text-field-ink">
            {label}
          </span>
        </div>
        <UserMenu />
      </div>
    </header>
  );
}
