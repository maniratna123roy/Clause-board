"use client";

export type StoredOp = {
  op_id: string;
  base_revision_id: string | null;
  type: string;
  block_id?: string | null;
  payload: Record<string, unknown>;
  created_at: string;
};

function storageKey(userId: string, documentId: string, branchId: string) {
  return `clauseboard:outbox:${userId}:${documentId}:${branchId}`;
}

export function readOutbox(userId: string, documentId: string, branchId: string): StoredOp[] {
  if (typeof window === "undefined" || !userId) return [];
  try {
    const raw = window.localStorage.getItem(storageKey(userId, documentId, branchId));
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? (parsed as StoredOp[]) : [];
  } catch {
    return [];
  }
}

export function writeOutbox(
  userId: string,
  documentId: string,
  branchId: string,
  ops: StoredOp[],
) {
  if (typeof window === "undefined" || !userId) return;
  const key = storageKey(userId, documentId, branchId);
  if (ops.length === 0) {
    window.localStorage.removeItem(key);
  } else {
    window.localStorage.setItem(key, JSON.stringify(ops));
  }
}

export function newOpId(): string {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return crypto.randomUUID();
  }
  return `op-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

