"use client";

import { LogOut } from "lucide-react";

import { useLogout } from "@/lib/api/hooks/use-session";
import { useSession } from "@/lib/auth/session-provider";
import { Avatar } from "@/components/ui/avatar";

export function UserMenu() {
  const { me } = useSession();
  const logout = useLogout();
  if (!me) return null;
  return (
    <details className="group relative">
      <summary className="flex cursor-pointer list-none items-center gap-2 rounded-full border border-transparent px-2 py-1.5 transition-all duration-200 hover:border-field-line hover:bg-field-soft">
        <Avatar name={me.name} />
        <span className="hidden text-[14px] font-medium text-field-ink sm:inline">{me.name}</span>
      </summary>
      <div className="animate-pop-in absolute right-0 top-12 z-40 w-64 rounded-2xl border border-rule bg-sheet p-4 text-[13px] text-graphite shadow-[0_18px_44px_-18px_rgba(0,0,0,0.5)]">
        <p className="font-medium text-graphite">{me.name}</p>
        <p className="truncate text-slate">{me.email}</p>
        <p className="mt-1 inline-flex rounded-full bg-plum-wash px-2 py-0.5 text-[11px] font-medium capitalize text-plum">
          {me.role} · {me.firm_name}
        </p>
        <button
          type="button"
          onClick={() => logout.mutate()}
          className="mt-3 inline-flex items-center gap-1.5 rounded-full px-2 py-1 text-oxblood transition-colors hover:bg-oxblood-wash"
        >
          <LogOut size={14} />
          Sign out
        </button>
      </div>
    </details>
  );
}
