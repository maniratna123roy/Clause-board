"use client";

import { useQuery } from "@tanstack/react-query";

import { api } from "@/lib/api/client";

export function useDashboard() {
  return useQuery({
    queryKey: ["dashboard"],
    queryFn: api.dashboard,
    retry: false,
    staleTime: 2 * 60_000,  // 2 min — only refetch when explicitly invalidated
  });
}
