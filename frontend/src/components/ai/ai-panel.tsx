"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Chip } from "@/components/ui/chip";
import { AiRequestCard } from "@/components/ai/ai-request-card";
import { api, type Block } from "@/lib/api/client";
import { useAiActions, useAiRequests, useContextList } from "@/lib/api/hooks/use-ai";
import { useToast } from "@/components/ui/toaster";
import { blockText } from "@/lib/utils/format";

const SCENARIOS = [
  ["NORMAL", "Normal"],
  ["DELAYED_RESULT", "Delayed result"],
  ["DUPLICATE_RESULT", "Duplicate result"],
  ["CANCELLED", "Cancelled reply"],
  ["RETRY_OLD_REPLY", "Retry old reply"],
  ["FAILED", "Provider failure"],
  ["CONTEXT_REMOVED", "Context removed"],
  ["ACCESS_REMOVED", "Access removed"],
];

export function AiPanel({
  caseId,
  docId,
  branchId,
  blocks,
  selection,
  onClose,
}: {
  caseId: string;
  docId: string;
  branchId: string;
  blocks: Block[];
  selection: { blockId: string; start: number; end: number; quote: string } | null;
  onClose: () => void;
}) {
  const { data } = useAiRequests(caseId);
  const context = useContextList(caseId);
  const actions = useAiActions(docId, branchId);
  const { toast } = useToast();
  const [blockId, setBlockId] = useState(selection?.blockId ?? blocks[0]?.id ?? "");
  const [instruction, setInstruction] = useState("Tighten this sentence.");
  const [scenario, setScenario] = useState("NORMAL");
  const [chosenContext, setChosenContext] = useState<string[]>([]);
  const requests = (data?.items ?? []).filter((item) => item.document_id === docId);
  const activeBlock = blocks.find((block) => block.id === blockId) ?? blocks[0];

  async function create() {
    if (!activeBlock) return;
    if (!instruction.trim()) {
      toast("Write an instruction first.", "error");
      return;
    }
    const useSelection = selection && selection.blockId === activeBlock.id;
    try {
      const result = await actions.create.mutateAsync({
        case_id: caseId,
        document_id: docId,
        branch_id: branchId,
        block_id: activeBlock.id,
        start: useSelection ? selection.start : 0,
        end: useSelection ? selection.end : blockText(activeBlock).length,
        instruction: instruction.trim(),
        context_item_ids: chosenContext,
        scenario,
      });
      if (result.status === "failed" && result.error_code === "CONTEXT_CHANGED") {
        toast("The case context changed after you asked.", "error");
      } else {
        toast("Rewrite requested.");
      }
    } catch (error) {
      toast(error instanceof Error ? error.message : "Could not start the request.", "error");
    }
  }

  return (
    <aside className="space-y-3 border-t border-rule pt-4">
      <div className="flex items-center justify-between">
        <h2 className="text-[18px]">AI suggestions</h2>
        <Button variant="ghost" type="button" onClick={onClose}>
          Hide
        </Button>
      </div>
      <div className="space-y-2 border border-rule bg-sheet p-3">
        <label className="block text-[12px] text-slate" htmlFor="ai-block">
          Paragraph
        </label>
        <select
          id="ai-block"
          value={activeBlock?.id ?? ""}
          onChange={(event) => setBlockId(event.target.value)}
          className="h-9 w-full rounded-full border border-rule bg-sheet px-3 text-[13px]"
        >
          {blocks.map((block, index) => (
            <option key={block.id} value={block.id}>
              {index + 1}. {blockText(block).slice(0, 52) || "(empty)"}
            </option>
          ))}
        </select>
        <label className="block text-[12px] text-slate" htmlFor="ai-instruction">
          Instruction
        </label>
        <input
          id="ai-instruction"
          value={instruction}
          onChange={(event) => setInstruction(event.target.value)}
          className="h-9 w-full rounded-full border border-rule bg-sheet px-3 text-[13px]"
        />
        <label className="block text-[12px] text-slate" htmlFor="ai-scenario">
          Demo scenario
        </label>
        <select
          id="ai-scenario"
          value={scenario}
          onChange={(event) => setScenario(event.target.value)}
          className="h-9 w-full rounded-full border border-rule bg-sheet px-3 text-[13px]"
        >
          {SCENARIOS.map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
        {(context.data?.items.length ?? 0) > 0 ? (
          <fieldset>
            <legend className="text-[12px] text-slate">Case context to include</legend>
            <div className="mt-1 space-y-1">
              {context.data?.items.map((item) => (
                <label key={item.id} className="flex items-start gap-2 text-[13px]">
                  <input
                    type="checkbox"
                    checked={chosenContext.includes(item.id)}
                    onChange={(event) =>
                      setChosenContext((current) =>
                        event.target.checked
                          ? [...current, item.id]
                          : current.filter((id) => id !== item.id),
                      )
                    }
                  />
                  <span>{item.body}</span>
                </label>
              ))}
            </div>
          </fieldset>
        ) : null}
        <Button type="button" onClick={create} loading={actions.create.isPending} className="w-full">
          Rewrite selection
        </Button>
      </div>
      <div className="space-y-3">
        {requests.length === 0 ? (
          <p className="text-[13px] text-slate">
            No suggestions yet. Pick a paragraph and ask for a rewrite.
          </p>
        ) : (
          requests.map((request) => (
            <AiRequestCard
              key={request.id}
              request={request}
              onAccept={async () => {
                try {
                  await actions.accept.mutateAsync(request.id);
                  toast("Accepted suggestion.");
                } catch (error) {
                  toast(error instanceof Error ? error.message : "Could not accept.", "error");
                }
              }}
              onReject={async () => {
                try {
                  await actions.reject.mutateAsync(request.id);
                  toast("Rejected suggestion.");
                } catch (error) {
                  toast(error instanceof Error ? error.message : "Could not reject.", "error");
                }
              }}
              onUndo={async () => {
                try {
                  await actions.undo.mutateAsync(request.id);
                  toast("Suggestion undone.");
                } catch (error) {
                  toast(error instanceof Error ? error.message : "Could not undo.", "error");
                }
              }}
              onCancel={async () => {
                await actions.cancel.mutateAsync(request.id);
              }}
              onRetry={async () => {
                await actions.retry.mutateAsync(request.id);
              }}
              onFeedback={(rating) => {
                void api.aiFeedback(request.id, { rating });
              }}
            />
          ))
        )}
      </div>
      {actions.create.isPending ? <Chip tone="harbour">Running</Chip> : null}
    </aside>
  );
}
