"use client";

import { useRouter } from "next/navigation";
import { use, useState } from "react";

import { ReviewList } from "@/components/cases/review-list";
import { Button } from "@/components/ui/button";
import { Field } from "@/components/ui/field";
import { Skeleton } from "@/components/ui/skeleton";
import { useToast } from "@/components/ui/toaster";
import { useCase } from "@/lib/api/hooks/use-cases";
import { useDocument, useDocuments } from "@/lib/api/hooks/use-documents";
import { useCreateReview, useReviews } from "@/lib/api/hooks/use-reviews";
import { useCan } from "@/lib/auth/use-can";

export default function ReviewsPage({ params }: { params: Promise<{ caseId: string }> }) {
  const { caseId } = use(params);
  const router = useRouter();
  const { toast } = useToast();
  const { data: caseData } = useCase(caseId);
  const { can } = useCan(caseData?.allowed_actions);
  const { data, isLoading } = useReviews(caseId);
  const { data: docsData } = useDocuments(caseId);
  const documents = docsData?.items ?? [];
  const [docId, setDocId] = useState("");
  const [sourceBranch, setSourceBranch] = useState("");
  const [targetBranch, setTargetBranch] = useState("");
  const activeDocId = docId || documents[0]?.id || "";
  const { data: doc } = useDocument(activeDocId);
  const branches = doc?.branches ?? [];
  const createReview = useCreateReview(caseId);

  async function create() {
    if (!activeDocId || !sourceBranch || !targetBranch) {
      toast("Choose a document and two different branches.", "error");
      return;
    }
    try {
      const result = await createReview.mutateAsync({
        document_id: activeDocId,
        source_branch_id: sourceBranch,
        target_branch_id: targetBranch,
      });
      router.push(`/cases/${caseId}/reviews/${result.id}`);
    } catch (error) {
      toast(error instanceof Error ? error.message : "Could not request the review.", "error");
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-[18px] text-graphite">Reviews</h2>
        <p className="mt-1 text-[13px] text-slate">
          A review compares two branches of one document and locks approval to the exact
          combined text.
        </p>
      </div>
      {can("review.request") && documents.length > 0 ? (
        <div className="flex flex-wrap items-end gap-3 border-y border-rule py-4">
          <Field label="Document">
            <select
              value={activeDocId}
              onChange={(event) => {
                setDocId(event.target.value);
                setSourceBranch("");
                setTargetBranch("");
              }}
              className="h-9 rounded-full border border-rule bg-sheet px-3 text-[13px]"
            >
              {documents.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.title}
                </option>
              ))}
            </select>
          </Field>
          <Field label="Source branch">
            <select
              value={sourceBranch}
              onChange={(event) => setSourceBranch(event.target.value)}
              className="h-9 rounded-full border border-rule bg-sheet px-3 text-[13px]"
            >
              <option value="">Choose branch</option>
              {branches.map((branch) => (
                <option key={branch.id} value={branch.id}>
                  {branch.name}
                </option>
              ))}
            </select>
          </Field>
          <Field label="Target branch">
            <select
              value={targetBranch}
              onChange={(event) => setTargetBranch(event.target.value)}
              className="h-9 rounded-full border border-rule bg-sheet px-3 text-[13px]"
            >
              <option value="">Choose branch</option>
              {branches.map((branch) => (
                <option key={branch.id} value={branch.id}>
                  {branch.name}
                </option>
              ))}
            </select>
          </Field>
          <Button type="button" onClick={create} loading={createReview.isPending}>
            Request review
          </Button>
        </div>
      ) : null}
      {isLoading ? (
        <div className="space-y-3">
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-full" />
        </div>
      ) : (
        <ReviewList caseId={caseId} reviews={data?.items ?? []} />
      )}
    </div>
  );
}
