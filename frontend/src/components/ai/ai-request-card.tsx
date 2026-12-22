"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Chip } from "@/components/ui/chip";
import { ProposalDiff } from "@/components/ai/proposal-diff";
import type { AiRequest } from "@/lib/api/client";
import { formatTime } from "@/lib/utils/format";

function statusLabel(status: string, outcome: string | null) {
  if (status === "completed" && outcome === "accepted") return { label: "Applied", tone: "baize" as const };
  if (status === "completed" && outcome === "rejected") return { label: "Rejected", tone: "slate" as const };
  if (status === "waiting_for_review") return { label: "Ready to review", tone: "harbour" as const };
  if (status === "queued") return { label: "Queued", tone: "slate" as const };
  if (status === "running") return { label: "Running", tone: "harbour" as const };
  if (status === "cancelled") return { label: "Cancelled", tone: "slate" as const };
  return { label: "Failed", tone: "oxblood" as const };
}

function errorMessage(code: string | null) {
  if (code === "STALE_INPUT") {
    return "The text changed after you asked, so nothing was applied. Run it again on the current text.";
  }
  if (code === "CONTEXT_CHANGED") {
    return "The case context changed after you asked, so this reply was discarded. Run it again.";
  }
  if (code === "ACCESS_REMOVED") {
    return "Your access was removed while the request was running. The reply was not applied.";
  }
  if (code === "PROVIDER_FAILED") {
    return "The suggestion provider failed. Run it again on the current text.";
  }
  return code ?? "";
}

export function AiRequestCard({
  request,
  onAccept,
  onReject,
  onUndo,
  onCancel,
  onRetry,
  onFeedback,
}: {
  request: AiRequest;
  onAccept: () => void;
  onReject: () => void;
  onUndo: () => void;
  onCancel: () => void;
  onRetry: () => void;
  onFeedback: (rating: "up" | "down") => void;
}) {
  const [rated, setRated] = useState<string | null>(null);
  const badge = statusLabel(request.status, request.outcome);
  const selectionText = request.selection?.text ?? "";
  return (
    <article className="border-t border-rule pt-3">
      <div className="flex flex-wrap items-center gap-2">
        <Chip tone={badge.tone}>{badge.label}</Chip>
        <span className="text-[12px] text-slate">{formatTime(request.created_at)}</span>
      </div>
      <p className="mt-1.5 text-[13px] text-graphite">
        <span className="text-slate">Instruction: </span>
        {request.instruction}
      </p>
      {request.reply?.disposition === "proposal" ? (
        <div className="mt-2 space-y-1.5">
          <ProposalDiff before={selectionText} after={request.reply.body} />
          {request.status === "waiting_for_review" ? (
            <div className="flex flex-wrap gap-2">
              <Button type="button" className="h-8 px-3 text-[13px]" onClick={onAccept}>
                Accept suggestion
              </Button>
              <Button variant="secondary" type="button" className="h-8 px-3 text-[13px]" onClick={onReject}>
                Reject suggestion
              </Button>
            </div>
          ) : null}
        </div>
      ) : null}
      {request.status === "completed" && request.outcome === "accepted" ? (
        <div className="mt-2 flex flex-wrap gap-2">
          <Button variant="secondary" type="button" className="h-8 px-3 text-[13px]" onClick={onUndo}>
            Undo suggestion
          </Button>
          {rated ? (
            <span className="text-[12px] text-slate">Thank you for the feedback.</span>
          ) : (
            <>
              <Button variant="ghost" type="button" className="h-8 px-2 text-[13px]" onClick={() => { onFeedback("up"); setRated("up"); }}>
                Helpful
              </Button>
              <Button variant="ghost" type="button" className="h-8 px-2 text-[13px]" onClick={() => { onFeedback("down"); setRated("down"); }}>
                Not helpful
              </Button>
            </>
          )}
        </div>
      ) : null}
      {request.status === "failed" ? (
        <div className="mt-2 space-y-2">
          <p role="alert" className="text-[13px] text-oxblood">
            {errorMessage(request.error_code)}
          </p>
          <Button variant="secondary" type="button" className="h-8 px-3 text-[13px]" onClick={onRetry}>
            Run again on current text
          </Button>
        </div>
      ) : null}
      {request.status === "cancelled" ? (
        <div className="mt-2">
          <Button variant="secondary" type="button" className="h-8 px-3 text-[13px]" onClick={onRetry}>
            Run again on current text
          </Button>
        </div>
      ) : null}
      {request.status === "running" || request.status === "queued" ? (
        <div className="mt-2">
          <Button variant="secondary" type="button" className="h-8 px-3 text-[13px]" onClick={onCancel}>
            Cancel
          </Button>
        </div>
      ) : null}
    </article>
  );
}
