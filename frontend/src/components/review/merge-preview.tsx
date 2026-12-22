import type { Preview } from "@/lib/api/client";
import { blockText, shortHash } from "@/lib/utils/format";

export function MergePreview({ preview }: { preview: Preview }) {
  return (
    <section className="border-t border-rule pt-4">
      <h2 className="text-[18px]">Combined text</h2>
      <p className="mt-1 text-[13px] text-slate">
        Preview {preview.preview_no} · source{" "}
        <span className="font-mono text-[12px]">{shortHash(preview.source_rev_id)}</span>{" "}
        and target{" "}
        <span className="font-mono text-[12px]">{shortHash(preview.target_rev_id)}</span>{" "}
        · result hash{" "}
        <span className="font-mono text-[12px]">{shortHash(preview.result_hash)}</span>
      </p>
      <div className="mt-3 border-l-2 border-baize bg-sheet px-4 py-3">
        {preview.blocks.length === 0 ? (
          <p className="text-[13px] text-slate">The combined result has no paragraphs.</p>
        ) : (
          <div className="space-y-2">
            {preview.blocks.map((block) => (
              <p
                key={block.id}
                className={
                  block.type === "heading"
                    ? "font-serif text-[17px] font-semibold"
                    : "font-serif text-[15px] leading-[1.65]"
                }
              >
                {blockText(block)}
              </p>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
