"use client";

import type { PresenceEntry } from "@/lib/realtime/use-document-socket";

const colors = [
  "var(--author-1)",
  "var(--author-2)",
  "var(--author-3)",
  "var(--author-4)",
  "var(--author-5)",
];

function initials(name: string) {
  return name
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .join("");
}

export function PresenceStack({
  presence,
  currentUserId,
}: {
  presence: PresenceEntry[];
  currentUserId: string;
}) {
  const others = presence.filter((entry) => entry.user_id !== currentUserId);
  if (others.length === 0) return null;
  const names = others.map((entry) => entry.name).join(", ");
  const editing = others.filter((entry) => entry.state === "typing");
  return (
    <div className="flex items-center gap-1.5" title={`Here now: ${names}`}>
      <span className="sr-only">
        {names}
        {editing.length > 0 ? ` (${editing.map((entry) => entry.name).join(", ")} editing)` : ""}
      </span>
      {editing.length > 0 ? (
        <span className="animate-pop-in inline-flex items-center gap-1.5 rounded-full border border-gold/40 bg-gold-wash px-2.5 py-1 text-[12px] font-medium text-teal">
          <span aria-hidden className="h-1.5 w-1.5 animate-pulse rounded-full bg-gold" />
          {editing.map((entry) => entry.name.split(" ")[0]).join(", ")} editing
        </span>
      ) : null}
      {others.slice(0, 5).map((entry, index) => (
        <span
          key={entry.user_id}
          aria-hidden
          title={`${entry.name}${entry.state === "typing" ? " is editing" : " is here"}`}
          className="relative flex h-7 w-7 items-center justify-center rounded-[4px] text-[11px] font-medium text-white"
          style={{ backgroundColor: colors[index % colors.length] }}
        >
          {initials(entry.name)}
          {entry.state === "typing" ? (
            <span className="absolute -right-0.5 -top-0.5 h-2 w-2 rounded-full border border-sheet bg-gold" />
          ) : null}
        </span>
      ))}
    </div>
  );
}
