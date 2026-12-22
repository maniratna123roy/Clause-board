import { Chip } from "@/components/ui/chip";
import type { ReviewDetail } from "@/lib/api/client";
import { shortHash } from "@/lib/utils/format";

export function reviewStateTone(state: string) {
  if (state === "Approved" || state === "Merged") return "baize" as const;
  if (state === "Changes Requested") return "oxblood" as const;
  if (state === "In Review") return "ochre" as const;
  return "slate" as const;
}

export function reviewStateLabel(state: string) {
  if (state === "In Review") return "In review";
  if (state === "Changes Requested") return "Changes requested";
  return state;
}

const STEPS = ["Draft", "In Review", "Changes Requested", "Approved", "Merged"];

export function ReviewHeader({ review }: { review: ReviewDetail }) {
  const stepIndex = STEPS.indexOf(review.state);
  const baseId = review.preview?.base_rev_id;
  return (
    <header className="border-b border-rule pb-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-[26px]">{review.document_title}</h1>
          <p className="mt-1 text-[13px] text-slate">
            {review.source_branch_name} → {review.target_branch_name} · requested by{" "}
            {review.requested_by_name ?? "someone"}
          </p>
        </div>
        <Chip tone={reviewStateTone(review.state)}>{reviewStateLabel(review.state)}</Chip>
      </div>
      <p className="mt-2 text-[13px] text-slate">
        {baseId
          ? `Shared starting version: ${shortHash(baseId, 8)}`
          : "This review has no preview yet. Build a preview to find the shared starting version."}
      </p>
      <ol className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-[13px]">
        {STEPS.map((step, index) => (
          <li
            key={step}
            className={
              index === stepIndex
                ? "font-medium text-baize"
                : index < stepIndex
                  ? "text-slate"
                  : "text-slate/60"
            }
          >
            {index + 1}. {reviewStateLabel(step)}
          </li>
        ))}
      </ol>
    </header>
  );
}
