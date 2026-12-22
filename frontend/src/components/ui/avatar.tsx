import { cn } from "@/lib/utils/cn";

const palette = [
  "#9B3922", "#F2613F", "#481E14", "#C2512F", "#7D2E1C",
];

function colorFor(name: string) {
  let total = 0;
  for (const char of name) total += char.charCodeAt(0);
  return palette[total % palette.length];
}

export function Avatar({ name }: { name: string }) {
  const initials = name
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .join("");
  return (
    <span
      aria-hidden
      className={cn(
        "inline-flex h-7 w-7 items-center justify-center rounded-[4px] text-[11px] text-white",
      )}
      style={{ backgroundColor: colorFor(name) }}
    >
      {initials}
    </span>
  );
}
