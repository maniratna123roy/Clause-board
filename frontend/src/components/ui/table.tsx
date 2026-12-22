import type { ReactNode } from "react";

export function Table({ head, children }: { head: string[]; children: ReactNode }) {
  return (
    <div className="overflow-x-auto rounded-2xl border border-rule bg-sheet shadow-[0_12px_30px_-24px_rgba(12,12,12,0.5)]">
      <table className="w-full border-collapse text-[14px]">
        <thead>
          <tr className="border-b border-rule bg-paper/60 text-left text-[12px] uppercase tracking-[0.08em] text-slate">
            {head.map((title) => (
              <th key={title} className="px-4 py-2.5 font-medium">
                {title}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}

export function Row({ children }: { children: ReactNode }) {
  return (
    <tr className="border-b border-rule/70 transition-colors last:border-b-0 hover:bg-baize-wash/50">
      {children}
    </tr>
  );
}

export function Cell({ children }: { children: ReactNode }) {
  return <td className="px-4 py-3 align-middle">{children}</td>;
}
