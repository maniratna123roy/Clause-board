"use client";

import { MessageSquare } from "lucide-react";

import { CommentComposer } from "@/components/editor/comment-composer";
import { MarginNotes } from "@/components/editor/margin-notes";
import type { Comment } from "@/lib/api/client";

export function NotesPanel({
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
}: {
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
}) {
  const openCount = comments.filter((item) => item.status === "open" && !item.parent_id).length;
  return (
    <aside className="rounded-2xl border border-rule bg-sheet p-4 shadow-[0_18px_44px_-32px_rgba(12,12,12,0.65)]">
      <div className="flex items-center gap-2.5">
        <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-ochre text-white shadow-[0_6px_16px_-8px_rgba(242,97,63,0.8)]">
          <MessageSquare size={15} strokeWidth={1.75} />
        </span>
        <div>
          <h2 className="text-[17px] leading-tight">Margin notes</h2>
          <p className="text-[11px] text-slate">
            {openCount === 0 ? "No open notes" : `${openCount} open ${openCount === 1 ? "note" : "notes"}`}
          </p>
        </div>
      </div>

      {lastRemote ? (
        <p className="mt-3 rounded-xl border-l-2 border-sky bg-sky-wash px-3 py-2 text-[12px] text-sky">
          {lastRemote.author} changed a paragraph. Your change will be merged when it saves.
        </p>
      ) : null}

      {composer ? (
        <div className="mt-3">
          <CommentComposer
            quote={composer.quote}
            busy={createPending}
            onCancel={onCancelComposer}
            onSubmit={onSubmitComposer}
          />
        </div>
      ) : null}

      <div className="mt-4">
        <MarginNotes
          comments={comments}
          canComment={canComment}
          onResolve={onResolve}
          onReopen={onReopen}
          onReply={onReply}
        />
      </div>
    </aside>
  );
}
