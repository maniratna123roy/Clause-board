import type { DiffSegment } from "@/lib/api/client";
import { RedlineText } from "@/components/editor/diff-view";

function wordDiff(oldText: string, newText: string): DiffSegment[] {
  const before = oldText.split(/(\s+)/);
  const after = newText.split(/(\s+)/);
  const rows = before.length;
  const cols = after.length;
  const table: number[][] = Array.from({ length: rows + 1 }, () =>
    Array(cols + 1).fill(0),
  );
  for (let i = rows - 1; i >= 0; i -= 1) {
    for (let j = cols - 1; j >= 0; j -= 1) {
      table[i][j] =
        before[i] === after[j]
          ? table[i + 1][j + 1] + 1
          : Math.max(table[i + 1][j], table[i][j + 1]);
    }
  }
  const segments: DiffSegment[] = [];
  let i = 0;
  let j = 0;
  while (i < rows && j < cols) {
    if (before[i] === after[j]) {
      segments.push({ t: before[i], mark: "same" });
      i += 1;
      j += 1;
    } else if (table[i + 1][j] >= table[i][j + 1]) {
      segments.push({ t: before[i], mark: "delete" });
      i += 1;
    } else {
      segments.push({ t: after[j], mark: "insert" });
      j += 1;
    }
  }
  while (i < rows) {
    segments.push({ t: before[i], mark: "delete" });
    i += 1;
  }
  while (j < cols) {
    segments.push({ t: after[j], mark: "insert" });
    j += 1;
  }
  return segments;
}

export function ProposalDiff({ before, after }: { before: string; after: string }) {
  return (
    <div className="border border-rule bg-paper p-3">
      <RedlineText segments={wordDiff(before, after)} />
    </div>
  );
}
