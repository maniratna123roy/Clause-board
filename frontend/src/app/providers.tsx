"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState, type ReactNode } from "react";

import { SessionProvider } from "@/lib/auth/session-provider";
import { ToasterProvider } from "@/components/ui/toaster";

export function Providers({ children }: { children: ReactNode }) {
  const [client] = useState(
    () => new QueryClient({
      defaultOptions: {
        queries: {
          staleTime: 60_000,
          refetchOnWindowFocus: false,
          refetchOnReconnect: false,
        },
      },
    }),
  );
  return (
    <QueryClientProvider client={client}>
      <SessionProvider>
        <ToasterProvider>{children}</ToasterProvider>
      </SessionProvider>
    </QueryClientProvider>
  );
}
