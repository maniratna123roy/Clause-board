import type { ReactNode } from "react";

import { EmptyTray, NoMatch } from "@/components/brand/illustrations";

export function EmptyState({
  message,
  action,
  illustration = "tray",
}: {
  message: string;
  action?: ReactNode;
  illustration?: "tray" | "nomatch";
}) {
  return (
    <div className="flex flex-col items-center gap-3 rounded-2xl border border-dashed border-rule-strong bg-baize-wash px-6 py-10 text-center transition-all duration-300 hover:border-baize hover:shadow-[0_16px_40px_-28px_rgba(155,57,34,0.6)]">
      <span className="animate-float rounded-2xl bg-sheet p-3">
        {illustration === "nomatch" ? <NoMatch /> : <EmptyTray />}
      </span>
      <p className="max-w-md text-[14px] text-slate">{message}</p>
      {action}
    </div>
  );
}
