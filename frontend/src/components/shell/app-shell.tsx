"use client";

import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

import { TopBar } from "@/components/shell/top-bar";
import { SideNav } from "@/components/shell/side-nav";
import { cn } from "@/lib/utils/cn";

export function AppShell({ area, children }: { area: string; children: ReactNode }) {
  const pathname = usePathname();
  const isEditor = pathname.includes("/docs/");

  return (
    <div className="min-h-dvh bg-field">
      <TopBar area={area} />
      <div
        className={cn(
          "mx-auto flex gap-5 px-4 py-5 sm:px-6 sm:py-6",
          isEditor ? "max-w-[1680px]" : "max-w-[1400px]",
        )}
      >
        <aside className="hidden w-48 shrink-0 md:block">
          <div className="sticky top-20 rounded-2xl border border-rule bg-sheet p-2.5 shadow-[0_16px_40px_-28px_rgba(0,0,0,0.55)]">
            <SideNav />
          </div>
        </aside>
        <main className="min-h-[calc(100vh-7rem)] min-w-0 flex-1 rounded-[26px] border border-field-line bg-paper p-5 text-graphite shadow-[0_24px_60px_-40px_rgba(0,0,0,0.6)] sm:p-7">
          <div className="mb-4 md:hidden">
            <SideNav orientation="horizontal" />
          </div>
          {children}
        </main>
      </div>
    </div>
  );
}
