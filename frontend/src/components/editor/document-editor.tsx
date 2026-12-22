"use client";

import { useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";

import { Plus } from "lucide-react";

import { AccessRemovedBanner } from "@/components/shell/access-removed-banner";
import { DocumentSheet, type SheetSelection } from "@/components/editor/document-sheet";
import { EditorAside } from "@/components/editor/editor-aside";
import { EditorToolbar } from "@/components/editor/editor-toolbar";
import { HistoryDrawer } from "@/components/editor/history-drawer";
import { SourcePane } from "@/components/editor/source-pane";
import { Skeleton } from "@/components/ui/skeleton";
import { useToast } from "@/components/ui/toaster";
import type { Block, DocumentDetail } from "@/lib/api/client";
import {
  useCommentAction,
  useComments,
  useConflicts,
  useCreateComment,
  useResolveConflict,
} from "@/lib/api/hooks/use-documents";
import { useSession } from "@/lib/auth/session-provider";
import { useCan } from "@/lib/auth/use-can";
import { useDocumentSocket } from "@/lib/realtime/use-document-socket";
import { blockText } from "@/lib/utils/format";

export function DocumentEditor({
  caseId,
  docId,
  branchId,
  doc,
  cite,
}: {
  caseId: string;
  docId: string;
  branchId: string;
  doc: DocumentDetail;
  cite?: string;
}) {
  const router = useRouter();
  const client = useQueryClient();
  const { me } = useSession();
  const { toast } = useToast();
  const { can } = useCan(doc.allowed_actions);
  const canEdit = can("doc.edit");
  const canRewrite = can("ai.request");
  const [blocks, setBlocks] = useState<Block[]>(doc.blocks);
  const [selection, setSelection] = useState<SheetSelection | null>(null);
  const [composer, setComposer] = useState<{ blockId: string; quote: string } | null>(null);
  const [historyOpen, setHistoryOpen] = useState(false);
  const [showAi, setShowAi] = useState(false);
  const [showSource, setShowSource] = useState(false);
  const [showNotes, setShowNotes] = useState(true);
  const unsentRef = useRef<Map<string, string>>(new Map());
  const serverTextRef = useRef<Map<string, string>>(new Map());
  const draftTimersRef = useRef<Map<string, ReturnType<typeof setTimeout>>>(new Map());
  const draftTextRef = useRef<Map<string, string>>(new Map());
  const opTrackerRef = useRef<Map<string, { blockId: string; text: string }>>(new Map());
  const typingIdleRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const typingBlockRef = useRef<string | null>(null);
  const { data: conflictsData } = useConflicts(docId, branchId);
  const { data: commentsData } = useComments(docId, branchId);
  const createComment = useCreateComment(docId, branchId);
  const commentActions = useCommentAction(docId, branchId);
  const resolveConflict = useResolveConflict(docId, branchId);
  const conflicts = conflictsData?.items ?? [];

  const refresh = useCallback(() => {
    client.invalidateQueries({ queryKey: ["document", docId] });
    client.invalidateQueries({ queryKey: ["conflicts", docId, branchId] });
    client.invalidateQueries({ queryKey: ["comments", docId, branchId] });
    client.invalidateQueries({ queryKey: ["revisions", docId] });
    client.invalidateQueries({ queryKey: ["ai"] });
  }, [client, docId, branchId]);

  const socket = useDocumentSocket({
    documentId: docId,
    branchId,
    userId: me?.id ?? "",
    headRevisionId: doc.head_revision_id,
    enabled: Boolean(me?.id),
    onRefresh: refresh,
    onAck: (opId) => {
      const tracked = opTrackerRef.current.get(opId);
      if (!tracked) return;
      opTrackerRef.current.delete(opId);
      if (unsentRef.current.get(tracked.blockId) === tracked.text) {
        unsentRef.current.delete(tracked.blockId);
      }
    },
  });

  function manualRefresh() {
    refresh();
    socket.reconnect();
    toast("Reloaded the latest version.");
  }

  useEffect(() => {
    return () => {
      if (typingIdleRef.current) clearTimeout(typingIdleRef.current);
    };
  }, []);

  const editingByBlock: Record<string, string[]> = {};
  for (const entry of socket.presence) {
    if (entry.user_id === me?.id || !entry.block_id || entry.state !== "typing") continue;
    (editingByBlock[entry.block_id] ??= []).push(entry.name);
  }

  useEffect(() => {
    setBlocks((current) => {
      const localById = new Map(current.map((block) => [block.id, block]));
      return doc.blocks.map((serverBlock) => {
        const serverText = blockText(serverBlock);
        const prevServer = serverTextRef.current.get(serverBlock.id);
        const local = localById.get(serverBlock.id);
        const unsent = unsentRef.current.get(serverBlock.id);
        if (prevServer === undefined) serverTextRef.current.set(serverBlock.id, serverText);
        if (local && (serverText === unsent || (!canEdit && blockText(local) !== serverText))) {
          if (serverText === unsent) unsentRef.current.delete(serverBlock.id);
          return serverBlock;
        }
        if (local && unsentRef.current.has(serverBlock.id)) return local;
        return serverBlock;
      });
    });
  }, [doc.blocks, doc.head_revision_id, canEdit]);

  useEffect(() => {
    const merged = new Map(doc.blocks.map((block) => [block.id, blockText(block)]));
    serverTextRef.current = merged;
  }, [doc.head_revision_id, doc.blocks]);

  useEffect(() => {
    const timers = draftTimersRef.current;
    return () => {
      for (const timer of timers.values()) clearTimeout(timer);
      timers.clear();
    };
  }, []);

  function commitBlock(blockId: string, text: string) {
    const timer = draftTimersRef.current.get(blockId);
    if (timer) {
      clearTimeout(timer);
      draftTimersRef.current.delete(blockId);
    }
    draftTextRef.current.delete(blockId);
    if (!canEdit) return;
    if ((serverTextRef.current.get(blockId) ?? "") === text) return;
    if (unsentRef.current.get(blockId) === text) return;
    unsentRef.current.set(blockId, text);
    const opId = socket.enqueue({
      type: "update_block",
      block_id: blockId,
      payload: { text },
    });
    if (opId) opTrackerRef.current.set(opId, { blockId, text });
  }

  function markEditing(blockId: string, typing = true) {
    if (!canEdit) return;
    typingBlockRef.current = blockId;
    socket.sendPresence(blockId, typing ? "typing" : "online");
    if (typingIdleRef.current) clearTimeout(typingIdleRef.current);
    typingIdleRef.current = setTimeout(() => {
      socket.sendPresence(typingBlockRef.current, "online");
    }, 1800);
  }

  function handleFocusBlock(blockId: string) {
    markEditing(blockId);
  }

  function handleDraft(blockId: string, text: string) {
    setBlocks((current) =>
      current.map((block) =>
        block.id === blockId ? { ...block, content: [{ t: text }] } : block,
      ),
    );
    if (!canEdit) return;
    markEditing(blockId);
    draftTextRef.current.set(blockId, text);
    const previous = draftTimersRef.current.get(blockId);
    if (previous) clearTimeout(previous);
    const timer = setTimeout(() => {
      draftTimersRef.current.delete(blockId);
      const latest = draftTextRef.current.get(blockId);
      if (latest !== undefined) commitBlock(blockId, latest);
    }, 350);
    draftTimersRef.current.set(blockId, timer);
  }

  function handleCommit(blockId: string, text: string) {
    if (!canEdit) return;
    commitBlock(blockId, text);
    if (typingIdleRef.current) clearTimeout(typingIdleRef.current);
    typingBlockRef.current = null;
    socket.sendPresence(null, "online");
  }

  function handleInsertAfter(afterId: string) {
    if (!canEdit) return;
    const newId = `blk-${crypto.randomUUID().slice(0, 12)}`;
    const newBlock: Block = { id: newId, type: "paragraph", content: [{ t: "" }] };
    setBlocks((current) => {
      const index = current.findIndex((block) => block.id === afterId);
      const next = [...current];
      next.splice(index >= 0 ? index + 1 : next.length, 0, newBlock);
      return next;
    });
    socket.enqueue({
      type: "insert_block",
      block_id: newId,
      payload: { type: "paragraph", text: "", after_block_id: afterId },
    });
  }

  function handleDelete(blockId: string) {
    if (!canEdit) return;
    setBlocks((current) => current.filter((block) => block.id !== blockId));
    socket.enqueue({ type: "delete_block", block_id: blockId, payload: {} });
  }

  function handleMove(blockId: string, direction: "up" | "down") {
    if (!canEdit) return;
    const index = blocks.findIndex((block) => block.id === blockId);
    const targetIndex = direction === "up" ? index - 1 : index + 1;
    if (index < 0 || targetIndex < 0 || targetIndex >= blocks.length) return;
    const next = [...blocks];
    [next[index], next[targetIndex]] = [next[targetIndex], next[index]];
    setBlocks(next);
    const after = direction === "up" ? (next[targetIndex - 1]?.id ?? null) : next[targetIndex - 1].id;
    socket.enqueue({
      type: "move_block",
      block_id: blockId,
      payload: { after_block_id: after },
    });
  }

  async function handleResolve(
    conflictId: string,
    choice: "mine" | "theirs" | "custom",
    customText: string,
    reason: string,
  ) {
    try {
      await resolveConflict.mutateAsync({ conflictId, choice, customText, reason });
      socket.acknowledgeConflict();
      refresh();
      toast("Decision saved.");
    } catch (error) {
      toast(error instanceof Error ? error.message : "Could not save the decision.", "error");
    }
  }

  async function submitComment(body: string) {
    if (!composer) return;
    try {
      await createComment.mutateAsync({
        anchor_block_id: composer.blockId,
        quote: composer.quote,
        body,
      });
      setComposer(null);
      setSelection(null);
      toast("Comment added.");
    } catch (error) {
      toast(error instanceof Error ? error.message : "Could not add the comment.", "error");
    }
  }

  return (
    <div>
      <AccessRemovedBanner unsavedCount={socket.unsavedCount} />
      <EditorToolbar
        docId={docId}
        caseId={caseId}
        title={doc.title}
        branchId={branchId}
        branches={doc.branches}
        canEdit={canEdit}
        syncState={socket.syncState}
        pendingCount={socket.pendingCount}
        unsavedCount={socket.unsavedCount}
        savedAt={socket.savedAt}
        presence={socket.presence}
        currentUserId={me?.id ?? ""}
        onSwitchBranch={(nextBranch) =>
          router.push(`/cases/${caseId}/docs/${docId}?branch=${nextBranch}`)
        }
        showSource={showSource}
        showNotes={showNotes}
        showAi={showAi}
        onOpenHistory={() => setHistoryOpen(true)}
        onRestoreHead={() => refresh()}
        onRefresh={manualRefresh}
        onToggleSource={() => setShowSource((value) => !value)}
        onToggleNotes={() => setShowNotes((value) => !value)}
        onToggleAi={() => setShowAi((value) => !value)}
      />

      {showSource ? (
        <SourcePane
          caseId={caseId}
          originFileId={doc.origin_source_file_id}
          cite={cite}
          onClose={() => setShowSource(false)}
        />
      ) : null}

      <div
        className={
          showAi || showNotes
            ? "mt-5 grid gap-5 xl:grid-cols-[minmax(0,1fr)_320px]"
            : "mt-5"
        }
      >
        <section className="min-w-0">
          <div className="mx-auto max-w-[860px] rounded-2xl border border-rule/70 bg-sheet p-6 shadow-[0_2px_4px_rgba(12,12,12,0.04),0_24px_60px_-36px_rgba(12,12,12,0.4)] sm:p-10">
            <DocumentSheet
              blocks={blocks}
              canEdit={canEdit}
              canRewrite={canRewrite}
              conflicts={conflicts}
              selection={selection}
              editingByBlock={editingByBlock}
              onDraftChange={handleDraft}
              onCommit={handleCommit}
              onFocusBlock={handleFocusBlock}
              onInsertAfter={handleInsertAfter}
              onDelete={handleDelete}
              onMove={handleMove}
              onSelection={setSelection}
              onComment={(selected) => {
                setComposer({ blockId: selected.blockId, quote: selected.quote });
                setShowNotes(true);
              }}
              onRewrite={(selected) => {
                setSelection(selected);
                setShowAi(true);
              }}
              onResolveConflict={handleResolve}
              resolvingId={null}
            />
            {canEdit ? (
              <button
                type="button"
                onClick={() => {
                  const last = blocks[blocks.length - 1];
                  if (last) handleInsertAfter(last.id);
                }}
                className="mt-6 flex w-full items-center justify-center gap-1.5 rounded-xl border border-dashed border-rule-strong py-2.5 text-[13px] font-medium text-slate transition-all duration-200 hover:border-baize hover:bg-baize-wash hover:text-baize"
              >
                <Plus size={14} />
                Add paragraph at the end
              </button>
            ) : null}
          </div>
        </section>

        <EditorAside
          caseId={caseId}
          docId={docId}
          branchId={branchId}
          blocks={blocks}
          selection={selection}
          showNotes={showNotes}
          showAi={showAi}
          comments={commentsData?.items ?? []}
          canComment={can("comment.create")}
          composer={composer}
          createPending={createComment.isPending}
          lastRemote={socket.lastRemote}
          onCancelComposer={() => setComposer(null)}
          onSubmitComposer={submitComment}
          onResolve={(id) => commentActions.resolve.mutate(id)}
          onReopen={(id) => commentActions.reopen.mutate(id)}
          onReply={(id, body) => commentActions.reply.mutate({ commentId: id, body })}
          onCloseAi={() => setShowAi(false)}
        />
      </div>
      {historyOpen ? (
        <HistoryDrawer
          docId={docId}
          branchId={branchId}
          canEdit={canEdit}
          onClose={() => setHistoryOpen(false)}
          onRestored={() => {
            setHistoryOpen(false);
            refresh();
          }}
        />
      ) : null}
    </div>
  );
}

export function DocumentEditorLoading() {
  return (
    <div className="space-y-4">
      <Skeleton className="h-6 w-64" />
      <Skeleton className="h-10 w-full" />
      <Skeleton className="h-72 w-full" />
    </div>
  );
}
