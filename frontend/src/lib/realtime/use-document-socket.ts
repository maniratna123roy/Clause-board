"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import {
  newOpId,
  readOutbox,
  writeOutbox,
  type StoredOp,
} from "@/lib/realtime/outbox";
import { openDocumentSocket } from "@/lib/realtime/socket";

export type SyncState = "saved" | "saving" | "offline" | "conflict" | "access-removed";

export type PresenceEntry = {
  user_id: string;
  name: string;
  state?: string;
  block_id?: string | null;
};

type RemoteEvent = {
  author: string;
  block_id?: string | null;
  revision_id?: string;
};

export function useDocumentSocket(options: {
  documentId: string;
  branchId: string;
  userId: string;
  headRevisionId: string | null;
  enabled: boolean;
  onRefresh: () => void;
  onConflict?: () => void;
  onAck?: (opId: string) => void;
}) {
  const { documentId, branchId, userId, headRevisionId, enabled, onRefresh, onConflict, onAck } =
    options;
  const [syncState, setSyncState] = useState<SyncState>("saved");
  const [presence, setPresence] = useState<PresenceEntry[]>([]);
  const [pendingCount, setPendingCount] = useState(0);
  const [unsavedCount, setUnsavedCount] = useState(0);
  const [savedAt, setSavedAt] = useState<string>("");
  const [simulateOffline, setSimulateOffline] = useState(() => {
    if (typeof window === "undefined") return false;
    return window.localStorage.getItem("clauseboard:simulate-offline") === "1";
  });
  const [lastRemote, setLastRemote] = useState<RemoteEvent | null>(null);

  const wsRef = useRef<WebSocket | null>(null);
  const outboxRef = useRef<StoredOp[]>([]);
  const headRef = useRef<string | null>(headRevisionId);
  const sentRef = useRef<Set<string>>(new Set());
  const goneRef = useRef(false);
  const simulateRef = useRef(false);
  const retryRef = useRef(0);
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const refreshRef = useRef(onRefresh);
  const conflictRef = useRef(onConflict);
  const ackRef = useRef(onAck);
  const joinedRef = useRef(false);

  refreshRef.current = onRefresh;
  conflictRef.current = onConflict;
  ackRef.current = onAck;
  simulateRef.current = simulateOffline;

  const persist = useCallback(
    (ops: StoredOp[]) => {
      outboxRef.current = ops;
      writeOutbox(userId, documentId, branchId, ops);
      setPendingCount(ops.length);
    },
    [userId, documentId, branchId],
  );

  const updateHead = useCallback((revisionId: string | null | undefined) => {
    if (revisionId) headRef.current = revisionId;
  }, []);

  useEffect(() => {
    if (headRevisionId) headRef.current = headRevisionId;
  }, [headRevisionId]);

  const flush = useCallback(() => {
    const ws = wsRef.current;
    if (!ws || ws.readyState !== WebSocket.OPEN || goneRef.current) return;
    if (!joinedRef.current) return;
    const next = outboxRef.current.find((op) => !sentRef.current.has(op.op_id));
    if (!next) return;
    sentRef.current.add(next.op_id);
    ws.send(
      JSON.stringify({
        ...next,
        base_revision_id: headRef.current ?? next.base_revision_id,
        client_id: userId,
      }),
    );
  }, [userId]);

  const connect = useCallback(() => {
    if (!enabled || !userId || goneRef.current || simulateRef.current) return;
    if (wsRef.current && wsRef.current.readyState <= WebSocket.OPEN) return;
    joinedRef.current = false;
    sentRef.current = new Set();
    if (typeof window !== "undefined" && "onLine" in navigator && !navigator.onLine) {
      setSyncState("offline");
    }
    const ws = openDocumentSocket(documentId, branchId, {
      onOpen: () => {
        retryRef.current = 0;
        ws.send(
          JSON.stringify({
            type: "hello",
            client_id: userId,
            last_revision_id: headRef.current,
          }),
        );
      },
      onMessage: (message) => {
        const kind = message.type;
        if (kind === "welcome") {
          joinedRef.current = true;
          const welcomeHead = (message.head_revision_id as string | null) ?? null;
          if (welcomeHead && headRef.current && welcomeHead !== headRef.current) {
            updateHead(welcomeHead);
            refreshRef.current();
          } else if (welcomeHead) {
            updateHead(welcomeHead);
          }
          if (Array.isArray(message.presence)) {
            setPresence(message.presence as PresenceEntry[]);
          }
          if (Array.isArray(message.open_conflicts) && message.open_conflicts.length > 0) {
            setSyncState("conflict");
            conflictRef.current?.();
          }
          flush();
          if (outboxRef.current.length === 0) setSyncState("saved");
          else setSyncState("saving");
        } else if (kind === "ack") {
          const opId = message.op_id as string;
          const acked = outboxRef.current.some((item) => item.op_id === opId);
          const remaining = outboxRef.current.filter((item) => item.op_id !== opId);
          if (acked) persist(remaining);
          updateHead((message.revision_id as string | null) ?? null);
          ackRef.current?.(opId);
          refreshRef.current();
          if (remaining.length === 0) {
            setSyncState("saved");
            setSavedAt(
              new Date().toLocaleTimeString("en-GB", {
                hour: "2-digit",
                minute: "2-digit",
              }),
            );
          } else {
            flush();
          }
        } else if (kind === "conflict") {
          const opId = message.op_id as string;
          const remaining = outboxRef.current.filter((item) => item.op_id !== opId);
          if (remaining.length !== outboxRef.current.length) persist(remaining);
          setSyncState("conflict");
          conflictRef.current?.();
          refreshRef.current();
        } else if (kind === "reject") {
          const opId = message.op_id as string | undefined;
          if (opId) {
            const remaining = outboxRef.current.filter((item) => item.op_id !== opId);
            persist(remaining);
            ackRef.current?.(opId);
          }
          if (message.reason === "ACCESS_REVOKED") {
            goneRef.current = true;
            setUnsavedCount(outboxRef.current.length);
            persist([]);
            setSyncState("access-removed");
          } else {
            flush();
          }
        } else if (kind === "remote_op") {
          updateHead((message.revision_id as string | null) ?? null);
          setLastRemote({
            author: String(message.author ?? "Someone"),
            block_id: (message.block_id as string | null) ?? null,
            revision_id: (message.revision_id as string | undefined) ?? undefined,
          });
          refreshRef.current();
        } else if (kind === "presence") {
          if (Array.isArray(message.presence)) {
            setPresence(message.presence as PresenceEntry[]);
          }
        } else if (kind === "access_revoked") {
          goneRef.current = true;
          setUnsavedCount(outboxRef.current.length);
          persist([]);
          setSyncState("access-removed");
        } else if (kind === "ai_progress") {
          refreshRef.current();
        }
      },
      onClose: (event) => {
        if (wsRef.current !== ws) return;
        joinedRef.current = false;
        wsRef.current = null;
        if (event.code === 4403 || goneRef.current) {
          goneRef.current = true;
          setUnsavedCount(outboxRef.current.length);
          persist([]);
          setSyncState("access-removed");
          return;
        }
        if (!simulateRef.current && enabled) {
          setSyncState("offline");
          const delay = Math.min(10_000, 500 * 2 ** retryRef.current) + Math.random() * 250;
          retryRef.current += 1;
          timerRef.current = setTimeout(() => connect(), delay);
        }
      },
    });
    wsRef.current = ws;
  }, [enabled, userId, documentId, branchId, updateHead, flush, persist]);

  useEffect(() => {
    if (!enabled || !userId) return;
    goneRef.current = false;
    const stored = readOutbox(userId, documentId, branchId);
    outboxRef.current = stored;
    setPendingCount(stored.length);
    setSyncState(stored.length > 0 ? "offline" : "saved");
    if (!simulateRef.current) connect();
    return () => {
      if (timerRef.current) clearTimeout(timerRef.current);
      const ws = wsRef.current;
      wsRef.current = null;
      joinedRef.current = false;
      if (ws && ws.readyState <= WebSocket.OPEN) ws.close();
    };
  }, [enabled, userId, documentId, branchId, connect]);

  useEffect(() => {
    const onStorage = (event: StorageEvent) => {
      if (event.key === "clauseboard:simulate-offline") {
        setSimulateOffline(event.newValue === "1");
      }
    };
    window.addEventListener("storage", onStorage);
    return () => window.removeEventListener("storage", onStorage);
  }, []);

  useEffect(() => {
    simulateRef.current = simulateOffline;
    if (simulateOffline) {
      if (timerRef.current) clearTimeout(timerRef.current);
      const ws = wsRef.current;
      wsRef.current = null;
      joinedRef.current = false;
      if (ws && ws.readyState <= WebSocket.OPEN) ws.close();
      setPresence([]);
      setSyncState("offline");
    } else if (enabled && !goneRef.current) {
      connect();
    }
  }, [simulateOffline, enabled, connect]);

  const enqueue = useCallback(
    (op: { type: string; block_id?: string | null; payload: Record<string, unknown> }) => {
      if (goneRef.current) return null;
      const stored: StoredOp = {
        op_id: newOpId(),
        base_revision_id: headRef.current,
        type: op.type,
        block_id: op.block_id ?? null,
        payload: op.payload,
        created_at: new Date().toISOString(),
      };
      if (op.type === "update_block" && op.block_id) {
        const pendingIndex = outboxRef.current.findIndex(
          (item) =>
            item.type === "update_block" &&
            item.block_id === op.block_id &&
            !sentRef.current.has(item.op_id),
        );
        if (pendingIndex >= 0) {
          const next = [...outboxRef.current];
          next[pendingIndex] = {
            ...next[pendingIndex],
            payload: op.payload,
            created_at: stored.created_at,
          };
          persist(next);
          setSyncState("saving");
          setLastRemote(null);
          if (!simulateRef.current) {
            connect();
            flush();
          }
          return next[pendingIndex].op_id;
        }
      }
      persist([...outboxRef.current, stored]);
      setSyncState("saving");
      setLastRemote(null);
      if (!simulateRef.current) {
        connect();
        flush();
      }
      return stored.op_id;
    },
    [persist, connect, flush],
  );

  const sendPresence = useCallback((blockId?: string | null, state = "online") => {
    const ws = wsRef.current;
    if (ws && ws.readyState === WebSocket.OPEN && joinedRef.current) {
      ws.send(
        JSON.stringify({ type: "presence", cursor_block_id: blockId ?? null, state }),
      );
    }
  }, []);

  const acknowledgeConflict = useCallback(() => {
    setSyncState((current) => {
      if (current !== "conflict") return current;
      return outboxRef.current.length > 0 ? "saving" : "saved";
    });
  }, []);

  const retryNow = useCallback(() => {
    setSimulateOffline(false);
    if (simulateRef.current) return;
    if (!wsRef.current) connect();
    else flush();
  }, [connect, flush]);

  const reconnect = useCallback(() => {
    setSimulateOffline(false);
    if (timerRef.current) clearTimeout(timerRef.current);
    const ws = wsRef.current;
    wsRef.current = null;
    joinedRef.current = false;
    sentRef.current = new Set();
    if (ws && ws.readyState <= WebSocket.OPEN) {
      try {
        ws.close();
      } catch {
        // ignore a socket that is already closed
      }
    }
    goneRef.current = false;
    setSyncState(outboxRef.current.length > 0 ? "saving" : "saved");
    connect();
    refreshRef.current();
  }, [connect]);

  return {
    syncState,
    presence,
    pendingCount,
    unsavedCount,
    savedAt,
    simulateOffline,
    setSimulateOffline,
    lastRemote,
    enqueue,
    sendPresence,
    acknowledgeConflict,
    retryNow,
    reconnect,
  };
}
