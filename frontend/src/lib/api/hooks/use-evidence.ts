"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  api,
  type FindingField,
  type ReferenceReport,
  type SourceBlock,
} from "@/lib/api/client";

export function useFindings(caseId: string) {
  return useQuery<{ fields: FindingField[] }>({
    queryKey: ["findings", caseId],
    queryFn: () => api.findings(caseId),
    retry: false,
    enabled: Boolean(caseId),
  });
}

export function useExtractFindings(caseId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () => api.extractFindings(caseId),
    onSuccess: () => client.invalidateQueries({ queryKey: ["findings", caseId] }),
  });
}

export function useCorrectFinding(caseId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({
      findingId,
      value_raw,
      reason,
      field_key,
    }: {
      findingId: string;
      value_raw: string;
      reason: string;
      field_key?: string | null;
    }) => api.correctFinding(findingId, { value_raw, reason, field_key }),
    onSuccess: () => client.invalidateQueries({ queryKey: ["findings", caseId] }),
  });
}

export function useConfirmFinding(caseId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (findingId: string) => api.confirmFinding(findingId),
    onSuccess: () => client.invalidateQueries({ queryKey: ["findings", caseId] }),
  });
}

export function useReferenceCheck(caseId: string, source: string, enabled = true) {
  return useQuery<ReferenceReport>({
    queryKey: ["references", caseId, source],
    queryFn: () => api.checkReferences(caseId, source),
    retry: false,
    enabled: Boolean(caseId && source && enabled),
  });
}

export function useSourceBlocksByFile(fileId: string) {
  return useQuery<{ items: SourceBlock[] }>({
    queryKey: ["source-blocks", fileId],
    queryFn: () => api.sourceBlocksByFile(fileId),
    retry: false,
    enabled: Boolean(fileId),
  });
}
