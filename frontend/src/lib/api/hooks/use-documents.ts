"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  api,
  type Comment,
  type ConflictRow,
  type DocumentDetail,
  type DocumentSummary,
  type RevisionDetail,
  type RevisionSummary,
} from "@/lib/api/client";

export function useDocuments(caseId: string) {
  return useQuery<{ items: DocumentSummary[] }>({
    queryKey: ["cases", caseId, "documents"],
    queryFn: () => api.documents(caseId),
    retry: false,
    enabled: Boolean(caseId),
  });
}

export function useDocument(docId: string, branchId?: string) {
  return useQuery<DocumentDetail>({
    queryKey: ["document", docId, branchId ?? "default"],
    queryFn: () => api.document(docId, branchId),
    retry: false,
    enabled: Boolean(docId),
  });
}

export function useImportAsDocument(caseId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ fileId, title }: { fileId: string; title?: string }) =>
      api.importAsDocument(fileId, title),
    onSuccess: () => client.invalidateQueries({ queryKey: ["cases", caseId, "documents"] }),
  });
}

export function useCreateBranch(docId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (payload: { name: string; from_revision_id: string }) =>
      api.createBranch(docId, payload),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: ["document", docId] });
      client.invalidateQueries({ queryKey: ["revisions", docId] });
    },
  });
}

export function useRevisions(docId: string, branchId?: string) {
  return useQuery<{ items: RevisionSummary[] }>({
    queryKey: ["revisions", docId, branchId ?? "all"],
    queryFn: () => api.revisions(docId, branchId),
    retry: false,
    enabled: Boolean(docId),
  });
}

export function useRevision(revisionId: string) {
  return useQuery<RevisionDetail>({
    queryKey: ["revision", revisionId],
    queryFn: () => api.revision(revisionId),
    retry: false,
    enabled: Boolean(revisionId),
  });
}

export function useDiff(fromId: string, toId: string, enabled = true) {
  return useQuery({
    queryKey: ["diff", fromId, toId],
    queryFn: () => api.diff(fromId, toId),
    retry: false,
    enabled: Boolean(fromId && toId && enabled),
  });
}

export function useSaveVersion(docId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ branchId, note }: { branchId: string; note?: string }) =>
      api.saveVersion(docId, branchId, note),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: ["revisions", docId] });
      client.invalidateQueries({ queryKey: ["document", docId] });
    },
  });
}

export function useRestoreRevision(docId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (revisionId: string) => api.restoreRevision(revisionId),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: ["revisions", docId] });
      client.invalidateQueries({ queryKey: ["document", docId] });
    },
  });
}

export function useConflicts(docId: string, branchId: string, status = "open") {
  return useQuery<{ items: ConflictRow[] }>({
    queryKey: ["conflicts", docId, branchId, status],
    queryFn: () => api.conflicts(docId, branchId, status),
    retry: false,
    enabled: Boolean(docId && branchId),
    refetchInterval: 15_000,
  });
}

export function useResolveConflict(docId: string, branchId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({
      conflictId,
      choice,
      customText,
      reason,
    }: {
      conflictId: string;
      choice: string;
      customText?: string | null;
      reason: string;
    }) =>
      api.resolveConflict(conflictId, {
        choice,
        custom_text: customText ?? null,
        reason,
      }),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: ["conflicts", docId, branchId] });
      client.invalidateQueries({ queryKey: ["document", docId] });
    },
  });
}

export function useComments(docId: string, branchId: string) {
  return useQuery<{ items: Comment[] }>({
    queryKey: ["comments", docId, branchId],
    queryFn: () => api.comments(docId, branchId),
    retry: false,
    enabled: Boolean(docId && branchId),
  });
}

export function useCreateComment(docId: string, branchId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (payload: { anchor_block_id: string; quote: string; body: string }) =>
      api.createComment(docId, branchId, payload),
    onSuccess: () => client.invalidateQueries({ queryKey: ["comments", docId, branchId] }),
  });
}

export function useCommentAction(docId: string, branchId: string) {
  const client = useQueryClient();
  const refresh = () => client.invalidateQueries({ queryKey: ["comments", docId, branchId] });
  const resolve = useMutation({
    mutationFn: (commentId: string) => api.resolveComment(commentId),
    onSuccess: refresh,
  });
  const reopen = useMutation({
    mutationFn: (commentId: string) => api.reopenComment(commentId),
    onSuccess: refresh,
  });
  const reply = useMutation({
    mutationFn: ({ commentId, body }: { commentId: string; body: string }) =>
      api.replyComment(commentId, body),
    onSuccess: refresh,
  });
  return { resolve, reopen, reply };
}

