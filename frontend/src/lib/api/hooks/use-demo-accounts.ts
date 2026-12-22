"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api, type DemoAccount } from "@/lib/api/client";

export function useDemoAccounts(enabled: boolean) {
  return useQuery<{ items: DemoAccount[] }>({
    queryKey: ["demo-accounts"],
    queryFn: api.demoAccounts,
    retry: false,
    enabled,
  });
}

export function useDevActions() {
  const client = useQueryClient();
  const refresh = () => client.invalidateQueries();
  const reset = useMutation({
    mutationFn: () => api.devReset(),
    onSuccess: () => client.clear(),
  });
  const importReplacement = useMutation({
    mutationFn: () => api.devImportReplacement(),
    onSuccess: refresh,
  });
  const simulateConflict = useMutation({
    mutationFn: (payload: {
      document_id: string;
      branch_id: string;
      block_id?: string | null;
    }) => api.devSimulateConflict(payload),
    onSuccess: refresh,
  });
  const armFault = useMutation({
    mutationFn: (name: string) => api.devArmFault(name),
  });
  const invariants = useMutation({ mutationFn: () => api.devInvariants() });
  const aiRelease = useMutation({
    mutationFn: ({ requestId, duplicate }: { requestId: string; duplicate: boolean }) =>
      api.devAiRelease(requestId, duplicate),
    onSuccess: refresh,
  });
  const aiHold = useMutation({
    mutationFn: (hold: boolean) => api.devAiHold(hold),
    onSuccess: refresh,
  });
  const { data: demoAccounts } = useDemoAccounts(true);
  return {
    demoAccounts,
    reset,
    importReplacement,
    simulateConflict,
    armFault,
    invariants,
    aiRelease,
    aiHold,
  };
}
