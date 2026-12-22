import { cn } from "@/lib/utils/cn";

export function Skeleton({ className }: { className?: string }) {
  return (
    <div
      aria-hidden
      className={cn("h-3 rounded-full bg-[#efe3dd]", className)}
    />
  );
}
