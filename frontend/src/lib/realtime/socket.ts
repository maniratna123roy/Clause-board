"use client";

type SocketHandlers = {
  onOpen: () => void;
  onMessage: (message: Record<string, unknown>) => void;
  onClose: (event: CloseEvent) => void;
};

function socketUrl(documentId: string, branchId: string): string {
  const base = process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000";
  return `${base.replace(/\/$/, "")}/ws/documents/${documentId}/branches/${branchId}`;
}

export function openDocumentSocket(
  documentId: string,
  branchId: string,
  handlers: SocketHandlers,
): WebSocket {
  const ws = new WebSocket(socketUrl(documentId, branchId));
  ws.onopen = () => handlers.onOpen();
  ws.onmessage = (event) => {
    try {
      const parsed = JSON.parse(String(event.data));
      if (parsed && typeof parsed === "object") handlers.onMessage(parsed);
    } catch {
      // ignore malformed messages
    }
  };
  ws.onclose = (event) => handlers.onClose(event);
  return ws;
}
