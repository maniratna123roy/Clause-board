"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/input";
import type { ConflictRow } from "@/lib/api/client";

export function ConflictCard({
  conflict,
  busy,
  onResolve,
}: {
  conflict: ConflictRow;
  busy?: boolean;
  onResolve: (choice: "mine" | "theirs" | "custom", customText: string, reason: string) => void;
}) {
  const [mode, setMode] = useState<"mine" | "theirs" | "custom" | null>(null);
  const [reason, setReason] = useState("");
  const [customText, setCustomText] = useState(conflict.server_text ?? "");
  const [error, setError] = useState("");

  function submit() {
    if (!mode) {
      setError("Choose which wording to keep.");
      return;
    }
    if (!reason.trim()) {
      setError("Give a short reason for this decision.");
      return;
    }
    if (mode === "custom" && !customText.trim()) {
      setError("Write the combined text first.");
      return;
    }
    setError("");
    onResolve(mode, mode === "custom" ? customText : "", reason.trim());
  }

  return (
    <div className="border border-oxblood bg-oxblood-wash/60 p-4">
      <p className="text-[13px] font-medium text-oxblood">
        {conflict.client_name ?? "Someone"} changed this paragraph while you were offline.
        Both versions stay here until you decide.
      </p>
      <div className="mt-3 grid gap-3 md:grid-cols-3">
        <div>
          <p className="text-[12px] text-slate">Starting text</p>
          <p className="mt-1 border-l-2 border-rule-strong pl-2 font-serif text-[14px]">
            {conflict.base_text ?? "—"}
          </p>
        </div>
        <div>
          <p className="text-[12px] text-slate">Current</p>
          <p className="mt-1 border-l-2 border-baize pl-2 font-serif text-[14px]">
            {conflict.server_text ?? "—"}
          </p>
        </div>
        <div>
          <p className="text-[12px] text-slate">Their version</p>
          <p className="mt-1 border-l-2 border-oxblood pl-2 font-serif text-[14px]">
            {conflict.client_text ?? "—"}
          </p>
        </div>
      </div>
      {mode === "custom" ? (
        <div className="mt-3">
          <label className="text-[12px] text-slate" htmlFor={`custom-${conflict.id}`}>
            Combined text
          </label>
          <Textarea
            id={`custom-${conflict.id}`}
            value={customText}
            onChange={(event) => setCustomText(event.target.value)}
            className="mt-1 font-serif"
          />
        </div>
      ) : null}
      <div className="mt-3 flex flex-wrap items-center gap-2">
        <Button
          variant={mode === "mine" ? "primary" : "secondary"}
          type="button"
          onClick={() => setMode("mine")}
        >
          Keep my version
        </Button>
        <Button
          variant={mode === "theirs" ? "primary" : "secondary"}
          type="button"
          onClick={() => setMode("theirs")}
        >
          Keep their version
        </Button>
        <Button
          variant={mode === "custom" ? "primary" : "secondary"}
          type="button"
          onClick={() => setMode("custom")}
        >
          Edit combined text
        </Button>
      </div>
      <div className="mt-3 flex flex-col gap-2 sm:flex-row sm:items-end">
        <label className="flex-1 text-[12px] text-slate" htmlFor={`reason-${conflict.id}`}>
          Reason
          <input
            id={`reason-${conflict.id}`}
            value={reason}
            onChange={(event) => setReason(event.target.value)}
            className="mt-1 h-9 w-full rounded-full border border-rule bg-sheet px-4 text-[14px] text-graphite"
            placeholder="Why this version is right"
          />
        </label>
        <Button type="button" onClick={submit} loading={busy}>
          Save decision
        </Button>
      </div>
      {error ? (
        <p role="alert" className="mt-2 text-[13px] text-oxblood">
          {error}
        </p>
      ) : null}
    </div>
  );
}
