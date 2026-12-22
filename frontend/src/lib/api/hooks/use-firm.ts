"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "@/lib/api/client";

export function useFirmDirectory() {
  return useQuery({
    queryKey: ["firm"],
    queryFn: api.firmDirectory,
    retry: false,
  });
}

export function useCreateFirmInvitation() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (payload: { email: string; role: string }) =>
      api.createFirmInvitation(payload),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: ["firm"] });
      client.invalidateQueries({ queryKey: ["firm", "invitations"] });
    },
  });
}

export function useChangeFirmMemberRole() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ uid, role }: { uid: string; role: string }) =>
      api.changeFirmMemberRole(uid, role),
    onSuccess: () => client.invalidateQueries({ queryKey: ["firm"] }),
  });
}

export function useDeactivateFirmMember() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (uid: string) => api.deactivateFirmMember(uid),
    onSuccess: () => client.invalidateQueries({ queryKey: ["firm"] }),
  });
}

export function useFirmClients() {
  return useQuery({
    queryKey: ["firm", "clients"],
    queryFn: api.firmClients,
    retry: false,
  });
}

export function useCreateFirmClient() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (name: string) => api.createFirmClient(name),
    onSuccess: () => client.invalidateQueries({ queryKey: ["firm", "clients"] }),
  });
}
