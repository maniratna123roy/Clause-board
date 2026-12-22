import type { ReactNode } from "react";

export function Field({
  label,
  help,
  error,
  children,
}: {
  label: string;
  help?: string;
  error?: string;
  children: ReactNode;
}) {
  return (
    <label className="block space-y-1.5">
      <span className="text-[13px] font-medium text-graphite">{label}</span>
      {children}
      {error ? (
        <span role="alert" className="block text-[13px] text-oxblood">
          {error}
        </span>
      ) : help ? (
        <span className="block text-[13px] text-slate">{help}</span>
      ) : null}
    </label>
  );
}
