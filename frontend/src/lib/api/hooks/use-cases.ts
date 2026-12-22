"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  api,
  type CaseDetail,
  type CaseMember,
  type CaseSummary,
} from "@/lib/api/client";

export function useCases() {
  return useQuery<{ items: CaseSummary[] }>({
    queryKey: ["cases"],
    queryFn: api.cases,
    retry: false,
  });
}

export function useCase(id: string) {
  return useQuery<CaseDetail>({
    queryKey: ["cases", id],
    queryFn: () => api.case(id),
    retry: false,
    enabled: Boolean(id),
  });
}

export function useCreateCase() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (payload: { name: string; new_client_name?: string; client_id?: string; code?: string }) =>
      api.createCase(payload),
    onSuccess: () => client.invalidateQueries({ queryKey: ["cases"] }),
  });
}

export function useCaseMembers(id: string) {
  return useQuery({
    queryKey: ["cases", id, "members"],
    queryFn: () => api.caseMembers(id),
    retry: false,
    enabled: Boolean(id),
  });
}

export function useAssignablePeople(id: string) {
  return useQuery({
    queryKey: ["cases", id, "assignable-people"],
    queryFn: () => api.assignablePeople(id),
    retry: false,
    enabled: Boolean(id),
  });
}

export function useAssignMember(caseId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ userId, role }: { userId: string; role: string }) =>
      api.assignMember(caseId, userId, role),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: ["cases", caseId, "members"] });
      client.invalidateQueries({ queryKey: ["cases", caseId, "assignable-people"] });
    },
  });
}

export function useChangeMemberRole(caseId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ userId, role }: { userId: string; role: string }) =>
      api.changeMemberRole(caseId, userId, role),
    onSuccess: (updated: CaseMember) => {
      client.invalidateQueries({ queryKey: ["cases", caseId, "members"] });
      client.invalidateQueries({ queryKey: ["cases", caseId] });
      return updated;
    },
  });
}

export function useRemoveMember(caseId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (userId: string) => api.removeMember(caseId, userId),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: ["cases", caseId, "members"] });
      client.invalidateQueries({ queryKey: ["cases", caseId, "assignable-people"] });
    },
  });
}

export function useCaseInvitations(id: string) {
  return useQuery({
    queryKey: ["cases", id, "invitations"],
    queryFn: () => api.caseInvitations(id),
    retry: false,
    enabled: Boolean(id),
  });
}

export function useCreateCaseInvitation(caseId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (payload: { email: string; role: string }) =>
      api.createCaseInvitation(caseId, payload),
    onSuccess: () =>
      client.invalidateQueries({ queryKey: ["cases", caseId, "invitations"] }),
  });
}

export function useRevokeCaseInvitation(caseId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (invId: string) => api.revokeCaseInvitation(caseId, invId),
    onSuccess: () =>
      client.invalidateQueries({ queryKey: ["cases", caseId, "invitations"] }),
  });
}

export function useCaseActivity(id: string) {
  return useQuery({
    queryKey: ["cases", id, "activity"],
    queryFn: () => api.caseActivity(id),
    retry: false,
    enabled: Boolean(id),
  });
}

export function useCaseTree(id: string) {
  return useQuery({
    queryKey: ["cases", id, "tree"],
    queryFn: () => api.caseTree(id),
    retry: false,
    enabled: Boolean(id),
  });
}

export function useUploadFile(caseId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (formData: FormData) => api.uploadFile(caseId, formData),
    onSuccess: () => client.invalidateQueries({ queryKey: ["cases", caseId, "tree"] }),
  });
}

export function useCaseSearch(id: string, q: string) {
  return useQuery({
    queryKey: ["cases", id, "search", q],
    queryFn: () => api.caseSearch(id, q),
    retry: false,
    enabled: Boolean(id) && q.trim().length > 1,
  });
}
