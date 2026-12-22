"use client";

import { ArrowDown, ArrowUp, Plus, Trash2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import { ConflictCard } from "@/components/editor/conflict-card";
import type { Block, ConflictRow } from "@/lib/api/client";
import { blockText } from "@/lib/utils/format";

export type SheetSelection = {
  blockId: string;
  start: number;
  end: number;
  quote: string;
};

function BlockAction({
  label,
  disabled,
  onClick,
  tone = "slate",
  children,
}: {
  label: string;
  disabled?: boolean;
  onClick: () => void;
  tone?: "slate" | "oxblood";
  children: React.ReactNode;
}) {
  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      disabled={disabled}
      onClick={onClick}
      className={
        tone === "oxblood"
          ? "flex h-7 w-7 items-center justify-center rounded-full text-slate transition-colors hover:bg-oxblood-wash hover:text-oxblood disabled:opacity-30"
          : "flex h-7 w-7 items-center justify-center rounded-full text-slate transition-colors hover:bg-baize-wash hover:text-baize disabled:opacity-30"
      }
    >
      {children}
    </button>
  );
}

export function DocumentSheet({
  blocks,
  canEdit,
  canRewrite,
  conflicts,
  selection,
  editingByBlock,
  onDraftChange,
  onCommit,
  onFocusBlock,
  onInsertAfter,
  onDelete,
  onMove,
  onSelection,
  onComment,
  onRewrite,
  onResolveConflict,
  resolvingId,
}: {
  blocks: Block[];
  canEdit: boolean;
  canRewrite: boolean;
  conflicts: ConflictRow[];
  selection: SheetSelection | null;
  editingByBlock: Record<string, string[]>;
  onDraftChange: (blockId: string, text: string) => void;
  onCommit: (blockId: string, text: string) => void;
  onFocusBlock: (blockId: string) => void;
  onInsertAfter: (blockId: string) => void;
  onDelete: (blockId: string) => void;
  onMove: (blockId: string, direction: "up" | "down") => void;
  onSelection: (selection: SheetSelection | null) => void;
  onComment: (selection: SheetSelection) => void;
  onRewrite: (selection: SheetSelection) => void;
  onResolveConflict: (
    conflictId: string,
    choice: "mine" | "theirs" | "custom",
    customText: string,
    reason: string,
  ) => void;
  resolvingId: string | null;
}) {
  if (blocks.length === 0) {
    return <p className="text-[15px] text-slate">This version has no text yet.</p>;
  }
  return (
    <div className="space-y-3">
      {blocks.map((block, index) => {
        const value = blockText(block);
        const isHeading = block.type === "heading";
        const isList = block.type === "list_item";
        const blockConflicts = conflicts.filter((item) => item.block_id === block.id);
        const isSelected = selection?.blockId === block.id;
        const editors = editingByBlock[block.id] ?? [];
        return (
          <div key={block.id} className="group relative">
            {editors.length > 0 ? (
              <div className="animate-pop-in mb-1 flex flex-wrap items-center gap-1.5">
                <span className="inline-flex items-center gap-1.5 rounded-full border border-gold/40 bg-gold-wash px-2 py-0.5 text-[11px] font-medium text-teal">
                  <span
                    aria-hidden
                    className="h-1.5 w-1.5 animate-pulse rounded-full bg-gold"
                  />
                  {editors.join(", ")} {editors.length === 1 ? "is" : "are"} editing
                </span>
              </div>
            ) : null}
            <div className="flex items-start gap-2">
              {isList ? (
                <span aria-hidden className="mt-2.5 text-[17px] text-baize">
                  •
                </span>
              ) : null}
              <textarea
                aria-label={
                  isHeading
                    ? `Heading: ${value || "empty"}`
                    : `Paragraph ${index + 1}`
                }
                value={value}
                readOnly={!canEdit}
                rows={Math.max(1, Math.ceil(value.length / 62))}
                onChange={(event) => onDraftChange(block.id, event.target.value)}
                onFocus={() => onFocusBlock(block.id)}
                onBlur={(event) => onCommit(block.id, event.target.value)}
                onSelect={(event) => {
                  const target = event.currentTarget;
                  const start = target.selectionStart;
                  const end = target.selectionEnd;
                  if (end > start) {
                    onSelection({
                      blockId: block.id,
                      start,
                      end,
                      quote: target.value.slice(start, end),
                    });
                  } else if (isSelected) {
                    onSelection(null);
                  }
                }}
                className={
                  isHeading
                    ? "-mx-2 w-[calc(100%+1rem)] resize-none rounded-lg border-none bg-transparent px-2 py-1 font-serif text-[21px] font-semibold leading-[1.4] text-graphite transition-colors hover:bg-paper/70 focus:bg-sheet focus:outline-none focus:ring-2 focus:ring-baize/10"
                    : "-mx-2 w-[calc(100%+1rem)] resize-none rounded-lg border-none bg-transparent px-2 py-1 font-serif text-[17px] leading-[1.7] text-graphite transition-colors hover:bg-paper/70 focus:bg-sheet focus:outline-none focus:ring-2 focus:ring-baize/10"
                }
                style={editors.length > 0 ? { backgroundColor: "var(--gold-wash)" } : undefined}
              />
            </div>
            {canEdit ? (
              <div className="pointer-events-none absolute -top-3 right-0 flex items-center gap-0.5 rounded-full border border-rule bg-sheet px-1.5 py-1 opacity-0 shadow-[0_10px_24px_-14px_rgba(12,12,12,0.55)] transition-all duration-200 group-focus-within:pointer-events-auto group-focus-within:opacity-100 group-hover:pointer-events-auto group-hover:opacity-100">
                <BlockAction
                  label={`Move paragraph ${index + 1} up`}
                  disabled={index === 0}
                  onClick={() => onMove(block.id, "up")}
                >
                  <ArrowUp size={13} />
                </BlockAction>
                <BlockAction
                  label={`Move paragraph ${index + 1} down`}
                  disabled={index === blocks.length - 1}
                  onClick={() => onMove(block.id, "down")}
                >
                  <ArrowDown size={13} />
                </BlockAction>
                <BlockAction
                  label={`Insert paragraph after paragraph ${index + 1}`}
                  onClick={() => onInsertAfter(block.id)}
                >
                  <Plus size={14} />
                </BlockAction>
                <BlockAction
                  label={`Delete paragraph ${index + 1}`}
                  tone="oxblood"
                  onClick={() => onDelete(block.id)}
                >
                  <Trash2 size={13} />
                </BlockAction>
              </div>
            ) : null}
            {isSelected && selection ? (
              <div className="animate-pop-in mt-1.5 flex flex-wrap items-center gap-2 rounded-xl border border-plum/20 bg-plum-wash px-2.5 py-1.5">
                <span className="text-[12px] font-medium text-plum">Selected text</span>
                {canEdit ? (
                  <Button
                    type="button"
                    className="h-7 px-3 text-[12px]"
                    onClick={() => onComment(selection)}
                  >
                    Comment
                  </Button>
                ) : null}
                {canRewrite ? (
                  <Button
                    type="button"
                    variant="secondary"
                    className="h-7 px-3 text-[12px]"
                    onClick={() => onRewrite(selection)}
                  >
                    Rewrite selection
                  </Button>
                ) : null}
              </div>
            ) : null}
            {blockConflicts.map((conflict) => (
              <div key={conflict.id} className="mt-3">
                <ConflictCard
                  conflict={conflict}
                  busy={resolvingId === conflict.id}
                  onResolve={(choice, customText, reason) =>
                    onResolveConflict(conflict.id, choice, customText, reason)
                  }
                />
              </div>
            ))}
          </div>
        );
      })}
    </div>
  );
}
