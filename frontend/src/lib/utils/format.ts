import type { Block, BlockSpan } from "@/lib/api/client";

function spanText(spans: BlockSpan[]): string {
  return spans.map((span) => span.t).join("");
}

export function blockText(block: Block): string {
  return spanText(block.content);
}

export function shortHash(hash: string, length = 8): string {
  return hash ? hash.slice(0, length) : "—";
}

export function formatTime(iso: string | null | undefined): string {
  if (!iso) return "—";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return "—";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}
