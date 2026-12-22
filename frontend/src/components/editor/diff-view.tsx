"use client";

import type { DiffSegment } from "@/lib/api/client";
import { useDiff } from "@/lib/api/hooks/use-documents";
import { Skeleton } from "@/components/ui/skeleton";

export function RedlineText({ segments }: { segments: DiffSegment[] }) {
  return (
    <span className="font-serif text-[16px] leading-[1.65]">
      {segments.map((segment, index) => {
        if (segment.mark === "delete") {
          return (
            <del
              key={index}
              className="text-oxblood line-through decoration-oxblood/70"
              title="Removed"
            >
              {segment.t}
            </del>
          );
        }
        if (segment.mark === "insert") {
          return (
            <ins
              key={index}
              className="text-baize underline decoration-baize/70 underline-offset-2"
              title="Added"
            >
              {segment.t}
            </ins>
          );
        }
        return <span key={index}>{segment.t}</span>;
      })}
    </span>
  );
}

export function DiffView({ fromId, toId }: { fromId: string; toId: string }) {
  const { data, isLoading, isError } = useDiff(fromId, toId);
  if (isLoading) {
    return (
      <div className="space-y-2">
        <Skeleton className="h-4 w-full" />
        <Skeleton className="h-4 w-5/6" />
        <Skeleton className="h-4 w-2/3" />
      </div>
    );
  }
  if (isError) {
    return <p className="text-[13px] text-oxblood">Could not compare these versions.</p>;
  }
  const changed = (data?.blocks ?? []).filter((block) => block.change !== "unchanged");
  if (changed.length === 0) {
    return <p className="text-[13px] text-slate">No wording changed between these versions.</p>;
  }
  return (
    <div className="space-y-3">
      {changed.map((block) => (
        <div key={block.block_id} className="border-l-2 border-rule-strong pl-3">
          <p className="text-[11px] text-slate">{block.change}</p>
          <RedlineText segments={block.segments} />
        </div>
      ))}
    </div>
  );
}
