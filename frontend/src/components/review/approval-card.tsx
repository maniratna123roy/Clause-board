"use client";

import Link from "next/link";

import { Stamp } from "@/components/brand/stamp";
import { Button } from "@/components/ui/button";
import type { ReviewDetail } from "@/lib/api/client";
import { shortHash } from "@/lib/utils/format";

export function ApprovalCard({
  review,
  caseId,
  canApprove,
  canMerge,
  busyApprove,
  busyMerge,
  onApprove,
  onMerge,
}: {
  review: ReviewDetail;
  caseId: string;
  canApprove: boolean;
  canMerge: boolean;
  busyApprove?: boolean;
  busyMerge?: boolean;
  onApprove: () => void;
  onMerge: () => void;
}) {
  const approval = review.active_approval;
  const preview = review.preview;
  const readyToApprove = Boolean(
    preview && preview.conflicts.length === 0 && review.state === "In Review",
  );
  return (
    <section className="border-y border-rule py-4">
      <h2 className="text-[18px]">Approval</h2>
      {approval ? (
        <div className="mt-3">
          <Stamp
            approverName={approval.approver_name ?? "Partner"}
            resultHash={approval.result_hash}
            createdAt={approval.created_at}
            pressed
          />
          <p className="mt-2 text-[13px] text-graphite">
            Approved by {approval.approver_name ?? "Partner"} for{" "}
            {review.source_branch_name} {shortHash(approval.source_rev_id)} and{" "}
            {review.target_branch_name} {shortHash(approval.target_rev_id)}, combined text{" "}
            <span className="font-mono text-[12px]">
              {shortHash(approval.result_hash)}
            </span>
            .
          </p>
        </div>
      ) : review.stale_approval_message ? (
        <div className="mt-3">
          <Stamp
            approverName="Superseded"
            resultHash=""
            superseded
            caption={
              review.approval_history.find((item) => item.status === "superseded")
                ?.superseded_reason ?? "Superseded"
            }
          />
          <p className="mt-2 text-[13px] text-ochre">{review.stale_approval_message}</p>
        </div>
      ) : (
        <p className="mt-2 text-[13px] text-slate">
          No approval yet. Resolve every difference, then a partner approves the exact
          combined text.
        </p>
      )}

      {review.state === "Merged" && review.merged_revision_id ? (
        <p className="mt-3 text-[13px] text-baize">
          Merged as version{" "}
          <span className="font-mono">{shortHash(review.merged_revision_id)}</span>.{" "}
          <Link
            href={`/cases/${caseId}/docs/${review.document_id}?branch=${review.target_branch_id}`}
            className="underline underline-offset-4"
          >
            Open merged branch
          </Link>
        </p>
      ) : null}

      {canApprove && review.state !== "Merged" ? (
        <div className="mt-4 space-y-2">
          {readyToApprove ? (
            <Button type="button" onClick={onApprove} loading={busyApprove} className="w-full">
              Approve these versions
            </Button>
          ) : null}
          {preview && preview.conflicts.length > 0 ? (
            <p className="text-[12px] text-slate">
              Resolve every difference before approving this preview.
            </p>
          ) : null}
          {canMerge ? (
            <Button
              type="button"
              variant="secondary"
              disabled={!review.safe_to_merge}
              onClick={onMerge}
              loading={busyMerge}
              className="w-full"
            >
              Merge approved versions
            </Button>
          ) : null}
          {!review.safe_to_merge && approval ? (
            <p className="text-[12px] text-ochre">
              A branch changed after approval. Create a new preview and approve it again.
            </p>
          ) : null}
        </div>
      ) : null}
    </section>
  );
}
