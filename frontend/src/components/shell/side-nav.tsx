"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { FolderOpen, LayoutDashboard, Users } from "lucide-react";

import { cn } from "@/lib/utils/cn";
import { useSession } from "@/lib/auth/session-provider";

export function SideNav({ orientation = "vertical" }: { orientation?: "vertical" | "horizontal" }) {
  const pathname = usePathname();
  const { me } = useSession();

  const items = [
    { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
    { href: "/cases", label: "Cases", icon: FolderOpen },
    ...(me?.role === "partner" ? [{ href: "/firm", label: "People", icon: Users }] : []),
  ];
  const horizontal = orientation === "horizontal";

  return (
    <nav
      aria-label="Main"
      className={cn(
        horizontal ? "flex gap-2 overflow-x-auto pb-1" : "space-y-1.5",
      )}
    >
      {items.map((item) => {
        const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
        const Icon = item.icon;
        return (
          <Link
            key={item.href}
            href={item.href}
            prefetch={false}
            className={cn(
              "group flex items-center gap-2.5 rounded-full text-[14px] font-medium transition-all duration-200",
              horizontal ? "shrink-0 px-4 py-2" : "px-3.5 py-2.5",
              active
                ? "bg-teal text-white shadow-[0_8px_18px_-10px_rgba(155,57,34,0.9)]"
                : "text-slate hover:bg-baize-wash hover:text-graphite",
              !horizontal && !active && "hover:translate-x-1",
            )}
          >
            <Icon size={16} strokeWidth={1.75} className="shrink-0" />
            {item.label}
          </Link>
        );
      })}
    </nav>
  );
}
