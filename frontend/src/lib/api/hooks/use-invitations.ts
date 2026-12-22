"use client";

import { useMutation, useQuery } from "@tanstack/react-query";

import { api } from "@/lib/api/client";

export function useInvitationDetails(token: string) {
  return useQuery({
    queryKey: ["invitations", token],
    queryFn: () => api.invitationDetails(token),
    retry: false,
    enabled: Boolean(token),
  });
}

export function useAcceptInvitation(token: string) {
  return useMutation({
    mutationFn: (payload?: { name?: string; password?: string }) =>
      api.acceptInvitation(token, payload),
  });
}
