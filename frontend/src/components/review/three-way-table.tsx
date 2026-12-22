"use client";

import { Chip } from "@/components/ui/chip";
import { Skeleton } from "@/components/ui/skeleton";
import type { Preview } from "@/lib/api/client";
import { useRevision } from "@/lib/api/hooks/use-documents";
import { blockText } from "@/lib/utils/format";

type MergeConflict = {
  block_id: string;
  type: string;
  base_text: string;
  ours_text: string | null;
  theirs_text: string | null;
};

export function ThreeWayTable({ preview }: { preview: Preview }) {
  const base = useRevision(preview.base_rev_id);
  const target = useRevision(preview.target_rev_id);
  const source = useRevision(preview.source_rev_id);

  if (base.isLoading || target.isLoading || source.isLoading) {
    return (
      <div className="space-y-2">
        <Skeleton className="h-8 w-full" />
        <Skeleton className="h-8 w-full" />
        <Skeleton className="h-8 w-4/5" />
      </div>
    );
  }
  const baseBlocks = base.data?.blocks ?? [];
  const targetBlocks = target.data?.blocks ?? [];
  const sourceBlocks = source.data?.blocks ?? [];
  const conflicts = (preview.conflicts as unknown as MergeConflict[]).filter(
    (item) => item.block_id !== "__order__",
  );
  const ids: string[] = [];
  for (const list of [baseBlocks, targetBlocks, sourceBlocks]) {
    for (const block of list) if (!ids.includes(block.id)) ids.push(block.id);
  }
  const textOf = (list: { id: string; content: { t: string }[] }[], id: string) => {
    const found = list.find((block) => block.id === id);
    return found ? blockText(found as never) : "—";
  };
  const conflictMap = new Map(conflicts.map((item) => [item.block_id, item]));
  const resolutionMap = preview.resolutions as Record<string, { choice?: string }>;
  const rows = ids.filter((id) => {
    const baseText = textOf(baseBlocks, id);
    const targetText = textOf(targetBlocks, id);
    const sourceText = textOf(sourceBlocks, id);
    return !(baseText === targetText && targetText === sourceText);
  });

  if (rows.length === 0) {
    return <p className="text-[13px] text-slate">Both branches match the starting copy.</p>;
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse text-[13px]">
        <thead>
          <tr className="border-b border-rule-strong text-left text-slate">
            <th className="w-1/4 px-2 py-2 font-medium">Starting copy</th>
            <th className="w-1/4 px-2 py-2 font-medium">Target</th>
            <th className="w-1/4 px-2 py-2 font-medium">Source</th>
            <th className="w-1/4 px-2 py-2 font-medium">Decision</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((id) => {
            const conflict = conflictMap.get(id);
            const resolution = resolutionMap[id];
            let decision = <Chip tone="baize">Combined automatically</Chip>;
            if (conflict && !resolution) {
              decision = (
                <Chip tone="ochre">
                  {conflict.type === "delete_modify" ? "Needs your decision: delete or change" : "Needs your decision"}
                </Chip>
              );
            } else if (conflict && resolution?.choice) {
              decision = (
                <Chip tone="harbour">
                  {resolution.choice === "ours"
                    ? "Keep target"
                    : resolution.choice === "theirs"
                      ? "Keep source"
                      : "Custom text"}
                </Chip>
              );
            }
            return (
              <tr key={id} className="border-b border-rule align-top">
                <td className="px-2 py-2 font-serif text-[14px] leading-[1.6] text-slate">
                  {textOf(baseBlocks, id)}
                </td>
                <td className="px-2 py-2 font-serif text-[14px] leading-[1.6]">
                  {textOf(targetBlocks, id)}
                </td>
                <td className="px-2 py-2 font-serif text-[14px] leading-[1.6]">
                  {textOf(sourceBlocks, id)}
                </td>
                <td className="px-2 py-2">{decision}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
