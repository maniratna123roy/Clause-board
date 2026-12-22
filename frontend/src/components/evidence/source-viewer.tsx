"use client";

import { useEffect, useRef } from "react";

import { EmptyState } from "@/components/ui/empty-state";
import { Skeleton } from "@/components/ui/skeleton";
import { useSourceBlocksByFile } from "@/lib/api/hooks/use-evidence";

export function SourceViewer({
  fileId,
  cite,
  blockId,
  filename,
}: {
  fileId: string;
  cite?: string;
  blockId?: string;
  filename?: string;
}) {
  const { data, isLoading, isError } = useSourceBlocksByFile(fileId);
  const targetRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (blockId && targetRef.current) {
      targetRef.current.scrollIntoView({ block: "center" });
    }
  }, [blockId, data]);

  if (isLoading) {
    return (
      <div className="space-y-2 p-4">
        <Skeleton className="h-4 w-full" />
        <Skeleton className="h-4 w-5/6" />
        <Skeleton className="h-4 w-3/4" />
      </div>
    );
  }
  if (isError) {
    return (
      <div className="p-4">
        <EmptyState message="Source unavailable. The file is missing or you can't open it." />
      </div>
    );
  }
  const items = data?.items ?? [];
  if (items.length === 0) {
    return (
      <div className="p-4">
        <EmptyState message="No text content could be extracted from this file." />
      </div>
    );
  }
  return (
    <div className="space-y-3 p-4 font-serif text-[15px] leading-[1.65]">
      {filename ? <p className="font-sans text-[12px] text-slate">{filename}</p> : null}
      {items.map((block, index) => {
        const highlighted =
          (blockId && block.block_id === blockId) ||
          Boolean(cite && block.text.includes(cite));
        return (
          <div
            key={`${block.idx}-${index}`}
            ref={blockId && block.block_id === blockId ? targetRef : undefined}
            className={
              highlighted
                ? "border-l-2 border-baize bg-baize-wash px-2 py-1"
                : block.type === "heading"
                  ? "font-sans text-[14px] font-medium"
                  : ""
            }
          >
            {block.text}
          </div>
        );
      })}
    </div>
  );
}
