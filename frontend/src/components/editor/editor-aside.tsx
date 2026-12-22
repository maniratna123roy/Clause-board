"use client";

import { AiPanel } from "@/components/ai/ai-panel";
import type { SheetSelection } from "@/components/editor/document-sheet";
import { NotesPanel } from "@/components/editor/notes-panel";
import type { Block, Comment } from "@/lib/api/client";

export function EditorAside({
  caseId,
  docId,
  branchId,
  blocks,
  selection,
  showNotes,
  showAi,
  comments,
  canComment,
  composer,
  createPending,
  lastRemote,
  onCancelComposer,
  onSubmitComposer,
  onResolve,
  onReopen,
  onReply,
  onCloseAi,
}: {
  caseId: string;
  docId: string;
  branchId: string;
  blocks: Block[];
  selection: SheetSelection | null;
  showNotes: boolean;
  showAi: boolean;
  comments: Comment[];
  canComment: boolean;
  composer: { blockId: string; quote: string } | null;
  createPending: boolean;
  lastRemote: { author: string } | null;
  onCancelComposer: () => void;
  onSubmitComposer: (body: string) => void;
  onResolve: (id: string) => void;
  onReopen: (id: string) => void;
  onReply: (id: string, body: string) => void;
  onCloseAi: () => void;
}) {
  if (!showAi && !showNotes) return null;

  return (
    <div className="space-y-4 xl:sticky xl:top-20 xl:max-h-[calc(100vh-6rem)] xl:self-start xl:overflow-y-auto xl:pb-2">
      {showNotes ? (
        <NotesPanel
          comments={comments}
          canComment={canComment}
          composer={composer}
          createPending={createPending}
          lastRemote={lastRemote}
          onCancelComposer={onCancelComposer}
          onSubmitComposer={onSubmitComposer}
          onResolve={onResolve}
          onReopen={onReopen}
          onReply={onReply}
        />
      ) : null}
      {showAi ? (
        <AiPanel
          caseId={caseId}
          docId={docId}
          branchId={branchId}
          blocks={blocks}
          selection={selection}
          onClose={onCloseAi}
        />
      ) : null}
    </div>
  );
}
