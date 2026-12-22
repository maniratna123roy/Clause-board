"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { cn } from "@/lib/utils/cn";

export function Tabs({ tabs }: { tabs: { label: string; href: string }[] }) {
  const pathname = usePathname();

  return (
    <nav
      aria-label="Section tabs"
      className="flex gap-1 overflow-x-auto rounded-full border border-rule bg-sheet p-1 shadow-[0_10px_30px_-24px_rgba(12,12,12,0.6)]"
    >
      {tabs.map((tab) => {
        const isActive =
          tab.href === pathname ||
          (tab.href !== "/" && pathname.startsWith(tab.href + "/"));
        return (
          <Link
            key={tab.href}
            href={tab.href}
            className={cn(
              "whitespace-nowrap rounded-full px-4 py-1.5 text-[13px] font-medium transition-all duration-200",
              isActive
                ? "bg-teal text-white shadow-[0_6px_16px_-8px_rgba(155,57,34,0.8)]"
                : "text-slate hover:bg-baize-wash hover:text-graphite",
            )}
          >
            {tab.label}
          </Link>
        );
      })}
    </nav>
  );
}
