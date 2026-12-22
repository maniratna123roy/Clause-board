"use client";

import { createContext, useContext, useMemo, type ReactNode } from "react";

import type { Me } from "@/lib/api/client";
import { useMe } from "@/lib/api/hooks/use-session";

type SessionState = {
  me: Me | null;
  isLoading: boolean;
};

const SessionContext = createContext<SessionState>({ me: null, isLoading: true });

export function SessionProvider({ children }: { children: ReactNode }) {
  const { data, isLoading, isError } = useMe();

  // Stabilise the context value — only re-render consumers when me or isLoading
  // actually changes, not on every parent render.
  const value = useMemo<SessionState>(
    () => ({ me: isError ? null : (data ?? null), isLoading }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [data?.id, data?.role, data?.firm_id, isLoading, isError],
  );

  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}

export function useSession() {
  return useContext(SessionContext);
}
