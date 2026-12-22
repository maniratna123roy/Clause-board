"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api, type AiRequest, type ContextItem } from "@/lib/api/client";

export function useAiRequests(caseId: string) {
  return useQuery<{ items: AiRequest[] }>({
    queryKey: ["ai", caseId],
    queryFn: () => api.aiRequests(caseId),
    retry: false,
    enabled: Boolean(caseId),
    refetchInterval: 10_000,
  });
}

export function useContextList(caseId: string) {
  return useQuery<{ items: ContextItem[] }>({
    queryKey: ["context", caseId],
    queryFn: () => api.contextList(caseId),
    retry: false,
    enabled: Boolean(caseId),
  });
}

export function useCreateContext(caseId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (payload: {
      body: string;
      source_file_id?: string | null;
      source_block_id?: string | null;
    }) => api.createContext(caseId, payload),
    onSuccess: () => client.invalidateQueries({ queryKey: ["context", caseId] }),
  });
}

export function useUpdateContext(caseId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ contextId, body }: { contextId: string; body: string }) =>
      api.updateContext(contextId, body),
    onSuccess: () => client.invalidateQueries({ queryKey: ["context", caseId] }),
  });
}

export function useDeleteContext(caseId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (contextId: string) => api.deleteContext(contextId),
    onSuccess: () => client.invalidateQueries({ queryKey: ["context", caseId] }),
  });
}

export function useAiActions(docId: string, branchId: string) {
  const client = useQueryClient();
  const refresh = () => {
    client.invalidateQueries({ queryKey: ["ai"] });
    client.invalidateQueries({ queryKey: ["document", docId] });
    client.invalidateQueries({ queryKey: ["conflicts", docId, branchId] });
  };
  const create = useMutation({
    mutationFn: (payload: {
      case_id: string;
      document_id: string;
      branch_id: string;
      block_id: string;
      start?: number;
      end?: number;
      instruction: string;
      context_item_ids?: string[];
      scenario?: string;
    }) => api.createAiRequest(payload),
    onSuccess: refresh,
  });
  const cancel = useMutation({
    mutationFn: (requestId: string) => api.cancelAi(requestId),
    onSuccess: refresh,
  });
  const retry = useMutation({
    mutationFn: (requestId: string) => api.retryAi(requestId),
    onSuccess: refresh,
  });
  const accept = useMutation({
    mutationFn: (requestId: string) => api.acceptAi(requestId),
    onSuccess: refresh,
  });
  const reject = useMutation({
    mutationFn: (requestId: string) => api.rejectAi(requestId),
    onSuccess: refresh,
  });
  const undo = useMutation({
    mutationFn: (requestId: string) => api.undoAi(requestId),
    onSuccess: refresh,
  });
  return { create, cancel, retry, accept, reject, undo };
}
