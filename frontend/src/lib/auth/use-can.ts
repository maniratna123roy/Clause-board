"use client";

/** Reads the server-provided allowed_actions list; the server stays the authority. */

export function useCan(allowedActions: string[] | undefined) {
  return {
    can: (action: string) => Boolean(allowedActions?.includes(action)),
  };
}
