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
  return (
    <div className="flex items-center gap-1.5" title={`Here now: ${names}`}>
      <span className="sr-only">{names}</span>
      {others.slice(0, 5).map((entry, index) => (
        <span
          key={entry.user_id}
          aria-hidden
          title={`${entry.name}${entry.state === "typing" ? " is typing" : ""}`}
          className="flex h-7 w-7 items-center justify-center rounded-[4px] text-[11px] font-medium text-white"
          style={{ backgroundColor: colors[index % colors.length] }}
        >
          {initials(entry.name)}
        </span>
      ))}
    </div>
  );
}
