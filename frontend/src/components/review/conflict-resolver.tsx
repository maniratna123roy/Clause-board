"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/input";
import type { Preview } from "@/lib/api/client";

type MergeConflict = {
  block_id: string;
  type: string;
  base_text: string;
  ours_text: string | null;
  theirs_text: string | null;
};

type Decision = { choice: "ours" | "theirs" | "custom"; customText: string; reason: string };

export function ConflictResolver({
  preview,
  busy,
  onSave,
}: {
  preview: Preview;
  busy?: boolean;
  onSave: (
    resolutions: {
      block_id: string;
      choice: string;
      custom_text?: string | null;
      reason: string;
    }[],
  ) => void;
}) {
  const conflicts = preview.conflicts as unknown as MergeConflict[];
  const [decisions, setDecisions] = useState<Record<string, Decision>>({});
  const [error, setError] = useState("");

  if (conflicts.length === 0) {
    return (
      <p className="border-t border-rule pt-3 text-[13px] text-baize">
        Every difference has a decision. The combined text is ready for approval.
      </p>
    );
  }

  function update(blockId: string, patch: Partial<Decision>) {
    setDecisions((current) => ({
      ...current,
      [blockId]: {
        choice: current[blockId]?.choice ?? "ours",
        customText: current[blockId]?.customText ?? "",
        reason: current[blockId]?.reason ?? "",
        ...patch,
      },
    }));
  }

  function submit() {
    const payload = [];
    for (const conflict of conflicts) {
      const decision = decisions[conflict.block_id];
      if (!decision) {
        setError("Choose what to keep for every difference.");
        return;
      }
      if (!decision.reason.trim()) {
        setError("Give a short reason for each decision.");
        return;
      }
      if (decision.choice === "custom" && !decision.customText.trim()) {
        setError("Write the combined text first.");
        return;
      }
      payload.push({
        block_id: conflict.block_id,
        choice: decision.choice,
        custom_text: decision.choice === "custom" ? decision.customText : null,
        reason: decision.reason.trim(),
      });
    }
    setError("");
    onSave(payload);
  }

  const commentsKept = conflicts.filter((item) => item.block_id !== "__order__").length;

  return (
    <section className="border-t border-rule pt-4">
      <h2 className="text-[18px]">Resolve differences</h2>
      <p className="mt-1 text-[13px] text-slate">
        Each decision creates a new preview. Comments on {commentsKept}{" "}
        {commentsKept === 1 ? "paragraph" : "paragraphs"} will be kept.
      </p>
      <div className="mt-3 space-y-4">
        {conflicts.map((conflict) => {
          const decision = decisions[conflict.block_id] ?? {
            choice: "ours" as const,
            customText: conflict.ours_text ?? conflict.theirs_text ?? "",
            reason: "",
          };
          return (
            <article key={conflict.block_id} className="border border-rule p-3">
              <div className="grid gap-3 md:grid-cols-3">
                <div>
                  <p className="text-[12px] text-slate">Starting copy</p>
                  <p className="mt-1 font-serif text-[14px]">{conflict.base_text || "—"}</p>
                </div>
                <div>
                  <p className="text-[12px] text-slate">Target</p>
                  <p className="mt-1 border-l-2 border-baize pl-2 font-serif text-[14px]">
                    {conflict.ours_text ?? "Deleted in target"}
                  </p>
                </div>
                <div>
                  <p className="text-[12px] text-slate">Source</p>
                  <p className="mt-1 border-l-2 border-oxblood pl-2 font-serif text-[14px]">
                    {conflict.theirs_text ?? "Deleted in source"}
                  </p>
                </div>
              </div>
              <div className="mt-3 flex flex-wrap gap-2">
                {(["ours", "theirs", "custom"] as const).map((choice) => (
                  <Button
                    key={choice}
                    type="button"
                    variant={decision.choice === choice ? "primary" : "secondary"}
                    className="h-8 px-3 text-[13px]"
                    onClick={() =>
                      update(conflict.block_id, {
                        choice,
                        customText:
                          decisions[conflict.block_id]?.customText ||
                          conflict.ours_text ||
                          conflict.theirs_text ||
                          "",
                      })
                    }
                  >
                    {choice === "ours"
                      ? "Keep ours"
                      : choice === "theirs"
                        ? "Keep theirs"
                        : "Custom text"}
                  </Button>
                ))}
              </div>
              {decision.choice === "custom" ? (
                <div className="mt-2">
                  <label className="text-[12px] text-slate" htmlFor={`custom-${conflict.block_id}`}>
                    Combined text
                  </label>
                  <Textarea
                    id={`custom-${conflict.block_id}`}
                    value={decision.customText}
                    onChange={(event) =>
                      update(conflict.block_id, { customText: event.target.value })
                    }
                    className="mt-1 font-serif"
                  />
                </div>
              ) : null}
              <label className="mt-2 block text-[12px] text-slate" htmlFor={`reason-${conflict.block_id}`}>
                Reason
                <input
                  id={`reason-${conflict.block_id}`}
                  value={decision.reason}
                  onChange={(event) =>
                    update(conflict.block_id, { reason: event.target.value })
                  }
                  className="mt-1 h-9 w-full rounded-full border border-rule bg-sheet px-4 text-[14px]"
                  placeholder="Why this wording is right"
                />
              </label>
            </article>
          );
        })}
      </div>
      {error ? (
        <p role="alert" className="mt-2 text-[13px] text-oxblood">
          {error}
        </p>
      ) : null}
      <div className="mt-3">
        <Button type="button" onClick={submit} loading={busy}>
          Save decisions
        </Button>
      </div>
    </section>
  );
}
