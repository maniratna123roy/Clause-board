"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api, type ReviewDetail, type ReviewSummary } from "@/lib/api/client";

export function useReviews(caseId: string) {
  return useQuery<{ items: ReviewSummary[] }>({
    queryKey: ["reviews", caseId],
    queryFn: () => api.reviews(caseId),
    retry: false,
    enabled: Boolean(caseId),
  });
}

export function useReview(reviewId: string) {
  return useQuery<ReviewDetail>({
    queryKey: ["review", reviewId],
    queryFn: () => api.review(reviewId),
    retry: false,
    enabled: Boolean(reviewId),
  });
}

export function useCreateReview(caseId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (payload: {
      document_id: string;
      source_branch_id: string;
      target_branch_id: string;
      due_at?: string | null;
    }) => api.createReview(payload),
    onSuccess: () => client.invalidateQueries({ queryKey: ["reviews", caseId] }),
  });
}

export function useReviewActions(reviewId: string, caseId: string) {
  const client = useQueryClient();
  const refreshReview = () => {
    client.invalidateQueries({ queryKey: ["review", reviewId] });
    client.invalidateQueries({ queryKey: ["reviews", caseId] });
  };
  const buildPreview = useMutation({
    mutationFn: () => api.buildPreview(reviewId),
    onSuccess: refreshReview,
  });
  const saveResolutions = useMutation({
    mutationFn: (payload: {
      preview_id: string;
      resolutions: {
        block_id: string;
        choice: string;
        custom_text?: string | null;
        reason: string;
      }[];
    }) => api.saveResolutions(reviewId, payload),
    onSuccess: refreshReview,
  });
  const approve = useMutation({
    mutationFn: (previewId: string) =>
      api.approveReview(reviewId, previewId, `approve-${reviewId}-${previewId}`),
    onSuccess: refreshReview,
  });
  const merge = useMutation({
    mutationFn: () => api.mergeReview(reviewId, `merge-${reviewId}`),
    onSuccess: () => {
      refreshReview();
      client.invalidateQueries({ queryKey: ["document"] });
    },
  });
  const requestChanges = useMutation({
    mutationFn: (body: string) => api.requestChanges(reviewId, body),
    onSuccess: refreshReview,
  });
  const comment = useMutation({
    mutationFn: (body: string) => api.commentOnReview(reviewId, body),
    onSuccess: refreshReview,
  });
  return { buildPreview, saveResolutions, approve, merge, requestChanges, comment };
}
