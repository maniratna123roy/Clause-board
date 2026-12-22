"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Chip } from "@/components/ui/chip";
import { DiffView } from "@/components/editor/diff-view";
import { useRestoreRevision, useRevisions } from "@/lib/api/hooks/use-documents";
import { useToast } from "@/components/ui/toaster";
import { formatTime, shortHash } from "@/lib/utils/format";
import type { RevisionSummary } from "@/lib/api/client";

export function HistoryDrawer({
  docId,
  branchId,
  canEdit,
  onClose,
  onRestored,
}: {
  docId: string;
  branchId: string;
  canEdit: boolean;
  onClose: () => void;
  onRestored: (revisionId: string) => void;
}) {
  const { data, isLoading } = useRevisions(docId, branchId);
  const revisions: RevisionSummary[] = [...(data?.items ?? [])].reverse();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const restore = useRestoreRevision(docId);
  const { toast } = useToast();
  const selected = revisions.find((item) => item.id === selectedId) ?? revisions[0];
  const index = selected ? revisions.findIndex((item) => item.id === selected.id) : -1;
  const previous = index >= 0 ? revisions[index + 1] : undefined;

  async function handleRestore(revisionId: string) {
    try {
      const result = await restore.mutateAsync(revisionId);
      toast("Restored as a new version.");
      onRestored(result.revision_id);
    } catch (error) {
      toast(error instanceof Error ? error.message : "Could not restore this version.", "error");
    }
  }

  return (
    <aside className="fixed right-0 top-0 z-30 flex h-dvh w-full max-w-md flex-col border-l border-rule bg-sheet shadow-[0_8px_32px_rgba(12,12,12,.15)]">
      <div className="flex items-center justify-between border-b border-rule px-4 py-3">
        <h2 className="text-[18px]">History</h2>
        <Button variant="ghost" type="button" onClick={onClose}>
          Close
        </Button>
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto p-4">
        {isLoading ? (
          <p className="text-[13px] text-slate">Loading versions…</p>
        ) : revisions.length === 0 ? (
          <p className="text-[13px] text-slate">No saved versions yet.</p>
        ) : (
          <div className="space-y-4">
            <ul className="divide-y divide-rule border-y border-rule">
              {revisions.map((revision, position) => (
                <li key={revision.id}>
                  <button
                    type="button"
                    onClick={() => setSelectedId(revision.id)}
                    className={`w-full px-2 py-2 text-left text-[13px] ${
                      selected?.id === revision.id ? "bg-baize-wash" : "hover:bg-baize-wash/40"
                    }`}
                  >
                    <span className="font-medium text-graphite">
                      {revision.note || revision.kind}
                    </span>
                    <span className="ml-2 text-slate">
                      {revision.author_name ?? "System"} · {formatTime(revision.created_at)}
                    </span>
                    <span className="mt-0.5 block text-[12px] text-slate">
                      <Chip tone="slate">{revision.kind}</Chip>{" "}
                      <span className="font-mono">{shortHash(revision.content_hash)}</span>
                      {revision.parents.length > 0
                        ? ` · parent ${shortHash(revision.parents[0], 6)}`
                        : ""}
                    </span>
                    {position === 0 ? (
                      <span className="ml-2 text-[12px] text-baize">latest</span>
                    ) : null}
                  </button>
                </li>
              ))}
            </ul>
            {selected ? (
              <div>
                <div className="flex items-center justify-between">
                  <h3 className="text-[15px] text-graphite">Compare with previous</h3>
                  {canEdit ? (
                    <Button
                      variant="secondary"
                      type="button"
                      className="h-8 px-3 text-[13px]"
                      onClick={() => handleRestore(selected.id)}
                      loading={restore.isPending}
                    >
                      Restore as new version
                    </Button>
                  ) : null}
                </div>
                <div className="mt-2">
                  {previous ? (
                    <DiffView fromId={previous.id} toId={selected.id} />
                  ) : (
                    <p className="text-[13px] text-slate">This is the first version of this branch.</p>
                  )}
                </div>
              </div>
            ) : null}
          </div>
        )}
      </div>
    </aside>
  );
}
