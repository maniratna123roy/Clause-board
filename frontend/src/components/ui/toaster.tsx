"use client";

import {
  createContext,
  memo,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";

import { cn } from "@/lib/utils/cn";

type Tone = "default" | "success" | "error";
type Toast = { id: string; message: string; tone: Tone };
type ToastCtx = { add: (message: string, tone?: Tone) => void };

const ToastContext = createContext<ToastCtx>({ add: () => undefined });

export function useToast() {
  const ctx = useContext(ToastContext);
  return { toast: ctx.add };
}

// ─── ToastItem ───────────────────────────────────────────────────────────────
// Memoised so the list doesn't re-render all items when one is added/removed.
const ToastItem = memo(function ToastItem({
  t,
  onDismiss,
}: {
  t: Toast;
  onDismiss: (id: string) => void;
}) {
  useEffect(() => {
    const timer = setTimeout(() => onDismiss(t.id), 4000);
    return () => clearTimeout(timer);
  }, [t.id, onDismiss]);

  const styles: Record<Tone, string> = {
    default: "bg-graphite text-sheet",
    success: "bg-baize text-sheet",
    error: "bg-oxblood text-sheet",
  };

  return (
    <div
      role="status"
      className={cn(
        "flex items-center gap-3 rounded-xl px-4 py-3 text-[14px]",
        "shadow-[0_4px_16px_rgba(12,12,12,0.2)]",
        styles[t.tone],
      )}
    >
      <span>{t.message}</span>
      <button
        type="button"
        aria-label="Dismiss"
        onClick={() => onDismiss(t.id)}
        className="ml-auto shrink-0 opacity-70 hover:opacity-100"
      >
        ✕
      </button>
    </div>
  );
});

// ─── ToastPortal ─────────────────────────────────────────────────────────────
// Rendered as a sibling to children so toast state changes never re-render
// the app tree.
function ToastPortal({ toasts, onDismiss }: { toasts: Toast[]; onDismiss: (id: string) => void }) {
  if (toasts.length === 0) return null;
  return (
    <div
      aria-live="polite"
      aria-atomic="false"
      className="fixed bottom-4 left-4 z-50 flex w-80 flex-col gap-2"
    >
      {toasts.map((t) => (
        <ToastItem key={t.id} t={t} onDismiss={onDismiss} />
      ))}
    </div>
  );
}

// ─── ToasterProvider ─────────────────────────────────────────────────────────
// children is never re-rendered when toasts change — only ToastPortal re-renders.
export function ToasterProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);
  const idRef = useRef(0);

  const add = useCallback((message: string, tone: Tone = "default") => {
    const id = String(++idRef.current);
    setToasts((prev) => [...prev, { id, message, tone }]);
  }, []);

  const dismiss = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  return (
    <ToastContext.Provider value={{ add }}>
      {children}
      <ToastPortal toasts={toasts} onDismiss={dismiss} />
    </ToastContext.Provider>
  );
}
