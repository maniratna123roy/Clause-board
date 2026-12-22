import { Sparkles } from "lucide-react";

import { ProposalDiff } from "@/components/ai/proposal-diff";
import { Chip } from "@/components/ui/chip";

export function AiExhibit() {
  return (
    <div className="hover-lift overflow-hidden rounded-[26px] border border-rule bg-sheet shadow-[0_24px_60px_-42px_rgba(12,12,12,0.55)]">
      <div className="flex items-center gap-2.5 border-b border-rule bg-rose-wash px-5 py-3">
        <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-rose text-white">
          <Sparkles size={15} strokeWidth={1.75} />
        </span>
        <p className="text-[13px] font-medium text-graphite">Proposal · rewrite for plain English</p>
      </div>
      <div className="space-y-4 p-5">
        <ProposalDiff
          before="The Seller's aggregate liability shall not exceed INR 3,000,000 in the aggregate."
          after="The Seller's total liability under this agreement must not exceed INR 3,000,000."
        />
        <div className="flex flex-wrap gap-2">
          <Chip tone="slate">Queued</Chip>
          <Chip tone="sky">Running</Chip>
          <Chip tone="plum">Ready to review</Chip>
          <Chip tone="teal">Applied</Chip>
          <Chip tone="rose">Stale</Chip>
        </div>
        <p className="rounded-xl border border-rose/20 bg-rose-wash/50 px-3 py-2 text-[13px] leading-relaxed text-slate">
          The text changed after you asked, so nothing was applied. Run it again on the
          current text.
        </p>
      </div>
    </div>
  );
}
