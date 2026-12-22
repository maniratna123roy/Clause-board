"use client";

import { notFound } from "next/navigation";
import { use, useState } from "react";

import { ApprovalCard } from "@/components/review/approval-card";
import { ApprovalHistory } from "@/components/review/approval-history";
import { ConflictResolver } from "@/components/review/conflict-resolver";
import { MergePreview } from "@/components/review/merge-preview";
import { ReviewHeader } from "@/components/review/review-header";
import { ThreeWayTable } from "@/components/review/three-way-table";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/input";
import { useToast } from "@/components/ui/toaster";
import { useCase } from "@/lib/api/hooks/use-cases";
import { useReview, useReviewActions } from "@/lib/api/hooks/use-reviews";
import { useCan } from "@/lib/auth/use-can";

export default function ReviewPage({
  params,
}: {
  params: Promise<{ caseId: string; reviewId: string }>;
}) {
  const { caseId, reviewId } = use(params);
  const { data: review, isLoading, isError } = useReview(reviewId);
  const { data: caseData } = useCase(caseId);
  const { can } = useCan(caseData?.allowed_actions);
  const actions = useReviewActions(reviewId, caseId);
  const { toast } = useToast();
  const [note, setNote] = useState("");

  if (isError) notFound();
  if (isLoading || !review) {
    return (
      <div className="space-y-3">
        <Skeleton className="h-8 w-72" />
        <Skeleton className="h-4 w-full" />
        <Skeleton className="h-48 w-full" />
      </div>
    );
  }

  const preview = review.preview;

  async function handleApprove() {
    if (!preview) return;
    try {
      await actions.approve.mutateAsync(preview.id);
      toast("Approved these versions.");
    } catch (error) {
      toast(error instanceof Error ? error.message : "Could not approve.", "error");
    }
  }

  async function handleMerge() {
    try {
      await actions.merge.mutateAsync();
      toast("Merged approved versions.");
    } catch (error) {
      toast(error instanceof Error ? error.message : "Could not merge.", "error");
    }
  }

  async function handleRequestChanges() {
    if (!note.trim()) {
      toast("Write what needs to change first.", "error");
      return;
    }
    try {
      await actions.requestChanges.mutateAsync(note.trim());
      setNote("");
      toast("Changes requested.");
    } catch (error) {
      toast(error instanceof Error ? error.message : "Could not request changes.", "error");
    }
  }

  async function handleComment() {
    if (!note.trim()) return;
    try {
      await actions.comment.mutateAsync(note.trim());
      setNote("");
      toast("Comment added.");
    } catch (error) {
      toast(error instanceof Error ? error.message : "Could not add the comment.", "error");
    }
  }

  return (
    <div>
      <ReviewHeader review={review} />
      <div className="mt-5 grid gap-6 lg:grid-cols-12">
        <main className="min-w-0 space-y-6 lg:col-span-8">
          {preview ? (
            <>
              <section>
                <h2 className="text-[18px]">Three-way comparison</h2>
                <div className="mt-2">
                  <ThreeWayTable preview={preview} />
                </div>
              </section>
              {can("review.request") ? (
                <ConflictResolver
                  key={preview.id}
                  preview={preview}
                  busy={actions.saveResolutions.isPending}
                  onSave={async (resolutions) => {
                    try {
                      await actions.saveResolutions.mutateAsync({
                        preview_id: preview.id,
                        resolutions,
                      });
                      toast("Decisions saved in a new preview.");
                    } catch (error) {
                      toast(error instanceof Error ? error.message : "Could not save decisions.", "error");
                    }
                  }}
                />
              ) : null}
              <MergePreview preview={preview} />
            </>
          ) : (
            <div>
              <p className="text-[14px] text-slate">
                This review has no preview yet. Build one to compare the two branches.
              </p>
              {can("review.request") ? (
                <Button
                  type="button"
                  className="mt-3"
                  onClick={() => actions.buildPreview.mutate()}
                  loading={actions.buildPreview.isPending}
                >
                  Build preview
                </Button>
              ) : null}
            </div>
          )}
        </main>
        <aside className="space-y-6 lg:col-span-4">
          <ApprovalCard
            review={review}
            caseId={caseId}
            canApprove={can("review.approve")}
            canMerge={can("merge.execute")}
            busyApprove={actions.approve.isPending}
            busyMerge={actions.merge.isPending}
            onApprove={handleApprove}
            onMerge={handleMerge}
          />
          {can("comment.create") || can("review.request_changes") ? (
            <section className="border-t border-rule pt-4">
              <h2 className="text-[18px]">Notes and changes</h2>
              <label className="mt-2 block text-[12px] text-slate" htmlFor="review-note">
                Comment or change request
              </label>
              <Textarea
                id="review-note"
                value={note}
                onChange={(event) => setNote(event.target.value)}
                className="mt-1 text-[14px]"
              />
              <div className="mt-2 flex flex-wrap gap-2">
                {can("comment.create") ? (
                  <Button
                    type="button"
                    variant="secondary"
                    className="h-8 px-3 text-[13px]"
                    onClick={handleComment}
                    loading={actions.comment.isPending}
                  >
                    Comment
                  </Button>
                ) : null}
                {can("review.request_changes") ? (
                  <Button
                    type="button"
                    className="h-8 px-3 text-[13px]"
                    onClick={handleRequestChanges}
                    loading={actions.requestChanges.isPending}
                  >
                    Request changes
                  </Button>
                ) : null}
              </div>
            </section>
          ) : null}
          <ApprovalHistory approvals={review.approval_history} events={review.events} />
        </aside>
      </div>
    </div>
  );
}
