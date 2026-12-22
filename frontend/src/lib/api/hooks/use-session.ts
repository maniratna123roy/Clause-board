"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api, type Me } from "@/lib/api/client";

export function useMe() {
  return useQuery<Me>({
    queryKey: ["me"],
    queryFn: api.me,
    retry: false,
    staleTime: 5 * 60_000,
  });
}

export function useLogin() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ email, password }: { email: string; password: string }) =>
      api.login(email, password),
    onSuccess: (me: Me) => client.setQueryData(["me"], me),
  });
}

export function useRegisterFirm() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: api.registerFirm,
    onSuccess: (me: Me) => client.setQueryData(["me"], me),
  });
}

export function useLogout() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: api.logout,
    onSuccess: () => {
      client.clear();
      window.location.href = "/login";
    },
  });
}
