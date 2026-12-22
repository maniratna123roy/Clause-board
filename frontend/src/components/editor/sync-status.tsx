"use client";

import type { SyncState } from "@/lib/realtime/use-document-socket";

const glyphs: Record<SyncState, string> = {
  saved: "✓",
  saving: "…",
  offline: "○",
  conflict: "!",
  "access-removed": "⊘",
};

const tones: Record<SyncState, string> = {
  saved: "text-baize",
  saving: "text-slate",
  offline: "text-ochre",
  conflict: "text-oxblood",
  "access-removed": "text-oxblood",
};

export function SyncStatus({
  state,
  pendingCount = 0,
  savedAt,
  unsavedCount = 0,
}: {
  state: SyncState;
  pendingCount?: number;
  savedAt?: string;
  unsavedCount?: number;
}) {
  let label = savedAt ? `All changes saved at ${savedAt}` : "All changes saved";
  if (state === "saving") label = "Saving…";
  else if (state === "offline") {
    label =
      pendingCount > 0
        ? `Offline, ${pendingCount} ${pendingCount === 1 ? "change" : "changes"} waiting`
        : "Offline";
  } else if (state === "conflict") label = "Needs your decision";
  else if (state === "access-removed") {
    label = `Access removed · ${unsavedCount} unsent ${
      unsavedCount === 1 ? "change was" : "changes were"
    } not saved`;
  }

  return (
    <span
      aria-live="polite"
      className={`inline-flex items-center gap-1.5 text-[13px] ${tones[state]}`}
    >
      <span aria-hidden className="font-mono text-[12px]">
        {glyphs[state]}
      </span>
      {label}
    </span>
  );
}
